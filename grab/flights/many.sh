# lines "tag|X json|args" on stdin, four at a time
i=0; while IFS='|' read -r tag x args; do (X="${x:-{\}}" timeout 130 python fly_grab.py $tag $((i%4)) $args > runs/$tag.txt 2>&1; grep SUM runs/$tag.txt || tail -n 2 runs/$tag.txt) & i=$((i+1)); [ $((i%4)) = 0 ] && wait; done; wait
