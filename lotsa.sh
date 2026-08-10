#!/bin/bash

file=$(mktemp)
ii=0
while [[ ii -lt 65536 ]]
do
	 echo $(( $(openssl rand 4 | od -A n -t uI) % 26 )) >> "${file}"
	 ii="$(( ii + 1 ))"
done
