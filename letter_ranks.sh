#!/bin/sh
awk '{
    for (i = 1; i <= length($0); i++) {
        c = substr($0, i, 1)
        printf "%d\n", index("ABCDEFGHIJKLMNOPQRSTUVWXYZ", toupper(c))
    }
}'
