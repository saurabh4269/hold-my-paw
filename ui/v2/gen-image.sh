#!/bin/bash
# usage: gen.sh PROMPT_FILE OUT_JPG [REF_JPG] ; FLUX.2-pro on Azure Foundry. Key read from env file, never printed.
set -e
source ~/.config/azure-burst/foundry.env
P="$(cat "$1")"
if [ -n "$3" ]; then
  REF=$(base64 -i "$3" | tr -d '\n')
  jq -n --arg p "$P" --arg r "$REF" '{model:"FLUX.2-pro",prompt:$p,width:1024,height:1152,input_image:$r}' > "$2.req.json"
else
  jq -n --arg p "$P" '{model:"FLUX.2-pro",prompt:$p,width:1024,height:1152}' > "$2.req.json"
fi
curl -s "https://${AZURE_FOUNDRY_RESOURCE}.services.ai.azure.com/providers/blackforestlabs/v1/flux-2-pro?api-version=preview" \
  -H "api-key: $AZURE_FOUNDRY_KEY" -H content-type:application/json -d @"$2.req.json" > "$2.resp.json"
rm -f "$2.req.json"
if jq -e '.data[0].b64_json' "$2.resp.json" >/dev/null 2>&1; then jq -r '.data[0].b64_json' "$2.resp.json" | base64 -d > "$2"; rm "$2.resp.json"; echo "ok $2"; else echo "FAIL $2"; head -c 600 "$2.resp.json"; fi
