#!/bin/sh
# usage: bots/op1/run.sh [script]  -- run and show a filtered log
cd /home/user/nh-sdk
nhsdk run op1 bots/op1/${1:-play.py} > /tmp/op1_last.log 2>&1
grep -v "^ *$" /tmp/op1_last.log | grep "msg\|RESULT\|COUNTS\|PRAY\|LOOT\|eat\|yn:\|E \|Traceback\|Error" | grep -v "You see here\|Count:\|swap places\|stop searching\|miss\|bites\|hits!\|You hit\|travel to\|instructions type\|harmlessly" | tail -${2:-25}
sed -n '/--- after the script ---/,$p' /tmp/op1_last.log | tail -${3:-25}
