for t in "$@"; do grep RESULT logs/$t.txt || { echo "== $t"; grep -v EOF logs/$t.txt | tail -n 2 | cut -c1-160; }; done
