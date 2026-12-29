# Draw on GitHub's machines, see README. Run it inside the repo
#   draw.sh ask <folder> <script> <what...>   new key, writes draw.json, commit and push that to start
#   draw.sh get <parts folder>                fetches the newest finished draw and unlocks it
#   draw.sh clean                             deletes the branch that get used, and the key
set -e; umask 077; K=~/.draw_key; cd "$(git rev-parse --show-toplevel)"
case "$1" in
ask) if [ -e $K ]; then echo "there is still a key from an earlier draw in $K, run clean first"; exit 1; fi
  F=$2 S=$3; shift 3; mkdir $K
  openssl req -x509 -newkey rsa:3072 -nodes -keyout $K/private.pem -outform DER -out $K/public.der -subj /CN=draw -days 30 2>/dev/null
  python3 - "$F" "$S" "$*" $K/public.der <<'P'
import sys,json,base64; f,s,w,k=sys.argv[1:]
open('draw.json','w').write(json.dumps({'folder':f,'script':s,'what':w,'key':base64.b64encode(open(k,'rb').read()).decode()},indent=1)+'\n')
P
  echo 'draw.json is ready, commit and push it';;
get) mkdir -p "$2"; n=0
  for b in $(git ls-remote origin 'refs/heads/draw-tmp-*' | sed 's/.*heads.//' | sort -t- -k3n); do
    git fetch -q --depth 1 origin "$b"
    for f in $(git ls-tree --name-only FETCH_HEAD | grep '\.locked$'); do
      git show "FETCH_HEAD:$f" > $K/x; if openssl cms -decrypt -binary -inform DER -in $K/x -inkey $K/private.pem -out "$2/${f%.locked}" 2>/dev/null; then echo "$b" >> $K/branches; echo "${f%.locked}"; n=$((n+1)); else rm -f "$2/${f%.locked}"; fi
    done
  done; rm -f $K/x; echo "$n parts";;
clean) for b in $(sort -u $K/branches 2>/dev/null); do case $b in draw-tmp-[0-9]*) git push -q origin --delete "$b" && echo "deleted $b";; esac; done; rm -r ~/.draw_key;;
*) sed -n 2,4p "$0"; exit 1;;
esac
