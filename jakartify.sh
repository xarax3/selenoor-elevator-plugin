#!/usr/bin/env bash
# jakartify.sh — Jira 10 (javax) plugin jar  ->  Jira 11 (jakarta) candidate
#
#   ./jakartify.sh <input.jar> [output.jar]
#
# What it does:
#   1. Rewrites javax.* Jakarta-EE packages to jakarta.* in bytecode, in the
#      OSGi MANIFEST (Import-Package / Export-Package) and inside nested jars.
#   2. Leaves javax.* JDK packages (crypto, sql, net.ssl, script, ...) alone —
#      those stay javax forever and must NOT be rewritten.
#   3. Reports what changed and what still looks risky.
#
# What it does NOT do:
#   - It cannot fix source-level use of Jira APIs that were removed in Jira 10
#     or 11. Those show up only when the host tries to resolve the bundle.
#   - It does not touch licensing.
set -euo pipefail

IN="${1:?usage: jakartify.sh <input.jar> [output.jar]}"
OUT="${2:-${IN%.jar}-jakarta.jar}"
HERE="$(cd "$(dirname "$0")" && pwd)"
TX="$HERE/tools/tx"
TX_DIST="$HERE/tools/tx-dist.jar"
TX_SHA256="3b8deb34c06be4d5620f81eba0b419de104a8ac9675389d6374da843501c255b"

if [[ ! -f "$IN" ]]; then
  echo "error: input jar not found: $IN" >&2
  exit 1
fi
if [[ -e "$OUT" && "$IN" -ef "$OUT" ]]; then
  echo "error: input and output refer to the same file: $IN" >&2
  exit 1
fi

if [[ ! -f "$TX_DIST" ]]; then
  echo "Fetching Eclipse Transformer 1.0.0 ..."
  mkdir -p "$HERE/tools"
  curl -fsSL -o "$TX_DIST" \
    "https://repo.maven.apache.org/maven2/org/eclipse/transformer/org.eclipse.transformer.cli/1.0.0/org.eclipse.transformer.cli-1.0.0-distribution.jar"
fi
printf '%s  %s\n' "$TX_SHA256" "$TX_DIST" | sha256sum --check --status || {
  echo "error: Eclipse Transformer checksum mismatch: $TX_DIST" >&2
  exit 1
}
if [[ ! -f "$TX/org.eclipse.transformer.cli-1.0.0.jar" || ! -d "$TX/libs" ]]; then
  mkdir -p "$TX"
  unzip -oq "$TX_DIST" -d "$TX"
fi

echo "==> transforming $IN"
rm -f "$OUT"
java -cp "$TX/org.eclipse.transformer.cli-1.0.0.jar:$TX/libs/*" \
     org.eclipse.transformer.cli.JakartaTransformerCLI "$IN" "$OUT" -o -w -q

# ---- repair: Eclipse Transformer appends ".jakarta" to Bundle-SymbolicName,
# ---- which then no longer matches Atlassian-Plugin-Key / atlassian-plugin.xml.
KEY="$(unzip -p "$OUT" META-INF/MANIFEST.MF | tr -d '\r' | sed -n 's/^Atlassian-Plugin-Key: *//p' | head -1)"
if [[ -n "$KEY" ]]; then
  python3 - "$OUT" "$KEY" <<'PYEOF'
import sys, zipfile, re, os
jar, key = sys.argv[1], sys.argv[2]
zin = zipfile.ZipFile(jar)
un = zin.read('META-INF/MANIFEST.MF').decode('utf-8').replace('\r\n','\n').replace('\n ','')
cur = re.search(r'^Bundle-SymbolicName:\s*(\S+)', un, re.M)
if not cur or cur.group(1) == key:
    zin.close(); print("    Bundle-SymbolicName already correct"); raise SystemExit
un = re.sub(r'^(Bundle-SymbolicName:\s*)\S+', r'\g<1>'+key, un, flags=re.M)
def fold(t):
    out=[]
    for line in t.split('\n'):
        b=line.encode();
        if len(b)<=72: out.append(line); continue
        out.append(b[:72].decode('utf-8','ignore')); rest=b[72:]
        while rest:
            out.append(' '+rest[:71].decode('utf-8','ignore')); rest=rest[71:]
    return '\r\n'.join(out)
newman = fold(un).encode()
tmp = jar + '.tmp'
zout = zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    data = newman if it.filename=='META-INF/MANIFEST.MF' else zin.read(it.filename)
    zi = zipfile.ZipInfo(it.filename, date_time=it.date_time); zi.external_attr = it.external_attr
    zi.compress_type = zipfile.ZIP_STORED if it.filename.endswith('/') else zipfile.ZIP_DEFLATED
    zout.writestr(zi, data)
zout.close(); zin.close(); os.replace(tmp, jar)
print(f"    Bundle-SymbolicName {cur.group(1)} -> {key}")
PYEOF
fi

# Fix ZIP timestamps and nested-JAR containers so the same input is reproducible.
python3 "$HERE/scripts/normalize_jar.py" "$OUT"

# ---- report -------------------------------------------------------------
unfold() { # unfold MANIFEST continuation lines
  unzip -p "$1" META-INF/MANIFEST.MF \
  | python3 -c 'import sys;d=sys.stdin.buffer.read().decode("utf-8","replace");print(d.replace("\r\n","\n").replace("\n ",""))'
}
imports() {
  unfold "$1" | grep -o '^Import-Package:.*' \
  | sed 's/^Import-Package: *//' | tr ',' '\n' | sed 's/;.*//' | sort -u
}

echo
echo "==> $OUT"
echo "--- jakarta.* now imported ---"
imports "$OUT" | grep '^jakarta' || echo "    (none — nothing needed rewriting)"
echo "--- javax.* remaining (JDK packages; these are CORRECT to keep) ---"
imports "$OUT" | grep '^javax' || echo "    (none)"

echo
echo "--- OSGi version ranges on imports (a range that stops below 11 blocks install) ---"
unfold "$OUT" | grep -o '^Import-Package:.*' \
| python3 -c '
import sys,re
s=sys.stdin.read()
parts=re.split(r",(?=(?:[^\"]*\"[^\"]*\")*[^\"]*$)",s)
v=[p.strip() for p in parts if "version=" in p]
print(f"    {len(parts)} imports, {len(v)} carry a version range")
for p in v: print("      "+p)
'

echo
echo "--- higher-risk host imports (jira-core internals / separate plugins) ---"
imports "$OUT" | grep -E '^com\.atlassian\.(streams|velocity|jira\.web\.action|jira\.web\.bean|jira\.propertyset|jira\.plugin\.profile)' \
  | sed 's/^/      /' || echo "      (none)"

echo
echo "Next: install $OUT on a Jira 11 test instance and read the log."
echo "  OSGi resolution failures name the exact missing package:"
echo "    grep -iE 'Unresolved constraint|missing requirement|osgi.wiring.package' \$JIRA_HOME/log/atlassian-jira.log"
