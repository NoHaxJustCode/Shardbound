cd /tmp/tw
for n in "$@"; do SHOTS=${SHOTS:-shots.py} timeout 550 /tmp/bp/bin/python scene.py $n > out/$n.log 2>&1; grep -q 'SHOT DONE' out/$n.log && echo "$n ok" || { echo "$n FAIL"; grep -A14 Traceback out/$n.log | tail -6; }; done
