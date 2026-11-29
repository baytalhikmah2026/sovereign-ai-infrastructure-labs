#!/usr/bin/env bash
# Print the hosts-file line that points the sovereign.local names at this lab machine.
set -eu
IP=$(hostname -I | awk '{print $1}')
echo "$IP api.sovereign.local chat.sovereign.local git.sovereign.local registry.sovereign.local grafana.sovereign.local"
