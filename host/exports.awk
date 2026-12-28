# Generate Blood wrappers, never IR. The compiler checks the restricted
# callback bodies and emits the platform calling convention. No compiler
# export frame may run before FS and the host allocator are initialized.
BEGIN { print "namespace bfhost" }
/^pub fn abi_/ {
    method=$3
    sub(/\(.*/, "", method)
    sym=substr(method,5)
    if (seen[sym]++) {print "duplicate " sym > "/dev/stderr"; exit 1}
    args=$0
    sub(/^[^(]*\(/, "", args)
    sub(/\).*/, "", args)
    effects=$0
    sub(/^.*needs *\{ */, "", effects)
    sub(/ *\}.*/, "", effects)
    result="u64"
    if (sym ~ /^(ceil|floor|trunc|fmod)$/) {
        want=(sym=="fmod" ? "x: f64, y: f64" : "x: f64")
        if (args!=want || $0 !~ /[)] *-> *f64 needs *[{]/) {
            print "unexpected math ABI " method > "/dev/stderr"; exit 1
        }
        result="f64"
    } else if ($0 !~ /[)] *-> *u64 needs *[{]/) {
        print "unexpected ABI signature " method > "/dev/stderr"; exit 1
    }
    params=args
    gsub(/: *(u64|f64)/, "", params)
    name=(sym ~ /^bf_/ ? sym : "bf_export_" sym)
    if (name!=sym) print name, sym > aliases
    print sym > list
    print "@c_fn(\"" name "\", signal_safe: true)"
    print "pub fn call_" sym "(" args ") -> " result " needs { " effects " } {"
    print "    " method "(" params ")"
    print "}"
    roots[++n]=name
}
END {
    print "pub extern service LinkRoots {"
    for (i=1;i<=n;i++) print "    @c_symbol(\"" roots[i] "\") fn root" i "() -> std.ffi.CFn<u64>"
    print "}\npub fn main() -> u8 {\n    provide { LinkRoots } {\n        let v = 0u64"
    for (i=1;i<=n;i++) print "        v ^= LinkRoots.root" i "().raw()"
    print "        v.to_u8()\n    }\n}"
}
