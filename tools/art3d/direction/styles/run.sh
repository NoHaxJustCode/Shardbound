cd /tmp/tw
for n in "$@"; do timeout 500 /tmp/bp/bin/python scene.py $n > out/$n.log 2>&1; grep -q 'SHOT DONE' out/$n.log && echo "$n ok" || { echo "$n FAIL"; grep -A12 Traceback out/$n.log | tail -5; }; done
/tmp/bp/bin/python quick.py "$@"
