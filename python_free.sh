#!/bin/bash

keys=26
ii=0
used=0
file="$(mktemp)"
echo "${file}"
while [[ used -lt keys ]]
do
	echo "$(( 1 + ( $(openssl rand 4 | od -A n -t uI) % keys ) )) ${ii}" >> "${file}"
	ii="$(( ii + 1 ))"
	used="$( sort -k 1 -u -n "${file}" | wc -l )"
done

result="$(mktemp)"
sort -s -k 1 -u -n ${file} | sort -k 2 -n | awk '{print $1}' > "${result}"
# rm "${file}"
cat "${result}"
echo "${result}"
wc -l "${file}"
