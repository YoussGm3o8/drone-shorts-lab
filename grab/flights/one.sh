X="$2" timeout 130 python fly_grab.py $1 $3 $4 $5 $6 $7 > runs/$1.txt 2>&1; grep SUM runs/$1.txt || tail -n 3 runs/$1.txt
