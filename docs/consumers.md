# Optional application integration checks

The consumer suite builds the Rewind archive, framer and insight and the iPerf monitor against the static host. It runs Rewind's offline insight, filter and worker tests and compares saved outputs with ordinary builds. The supplied DVR stays in use for recording and recovery checks.

Use clean Linux x86-64 source snapshots with their package manifests and the original Rewind tests, samples and bin/br-insight. Supply ordinary release binaries built from the same sources. Use the same Blood compiler for the host and applications. The report directory must contain summary.csv and the files required by the monitor's --report command.

~~~sh
export BLOOD=/path/to/blood
export BLOOD_CC=/path/to/clang-21
bash tests/consumers.sh /path/to/rewind /path/to/br-dvr \
    /path/to/iperf /path/to/ordinary-monitor /path/to/report-directory
~~~

The suite copies sources into a temporary directory and removes it on exit. Set TMPDIR to a writable directory with sufficient space. It requires Bash, GNU binutils, awk, timeout, Perl, and the normal host build tools. No network or capture hardware is used. Live device tests, Windows and full iPerf traffic generation remain outside this suite. Keep ordinary builds for applications requiring libcrypto or libatomic.

## BloodFlow

Run the following from the runtime root with Blood 0.0.24, Clang 21 and a trusted BloodFlow 1.4.0 release tree. Its lockfile and dependencies, including the Blood HTTP package, must be available in the compiler cache for the offline build.

~~~sh
bash tests/flow.sh /path/to/BloodFlow-v1.4 "$PWD/flow-links.json"
~~~

The script copies the project to scratch, replaces the runtime only in that copy and forces all 18 targets to rebuild. It runs the project's dependency audit, bootstrap, host ABI, offline host behavior, scaling and acceptance checks. The optional second argument receives the new link report. Keep the original release manifest for the original builds.

The Rewind and monitor suite above selects the local compiler when building copied packages. Rewind's original source targets Blood 0.0.22. Use Blood 0.0.25 for the combined trial. The suite requires GNU binutils and Python in addition to the application prerequisites. It audits the three static Rewind links and monitor link before exiting.
