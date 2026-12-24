#!/bin/bash
# one round: Wikipedia reserve lines on stdin -> missing players -> second-source check -> reserve_adds.csv / unconfirmed.tsv
cd "$(dirname "$0")" && python3 rescheck.py | grep -v '^no question' | python3 local2.py --write | grep -E "^(CONFIRMED|UNCONFIRMED|confirmed)" | awk '{print}' | tail -40
