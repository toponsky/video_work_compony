# Wan Workflow Template Recovery from ComfyUI History

When the local n8n template is stale (has unexpanded `{{ $json.xxx }}` expressions or uses outdated node IDs), extract the exact workflow from ComfyUI history:

```python
import subprocess, json

pid = '<prompt_id>'  # from a recent successful Wan submission

# Get history
r = subprocess.run(['ssh', 'liuyi@192.168.178.104',
    f'cmd /c "curl -s http://127.0.0.1:8188/history/{pid}"'],
    capture_output=True, text=True)
h = json.loads(r.stdout)
data = h[pid]

# The prompt field is a list: [int, str, dict, dict, list]
# Index 2 is the actual workflow nodes dict
prompt_list = data['prompt']
wf_nodes = prompt_list[2]

# Save as template
template = {'prompt': wf_nodes}
with open('wan22_template.json', 'w') as f:
    json.dump(template, f, indent=2)
```

## Key parameters to modify per shot

| Node | Input | Per-shot value |
|------|-------|---------------|
| LoadImage | `image` | `ep05/shot01_00001_.png` |
| CLIPTextEncode (+) | `text` | Shot-specific positive prompt |
| CLIPTextEncode (-) | `text` | Standard negative (shared) |
| WanImageToVideo | `width`, `height`, `length` | 480, 832, frames |
| ImageResizeKJv2 | `width`, `height` | 480, 832 |
| KSamplerAdvanced ×2 | `noise_seed` | Unique per shot |
| VHS_VideoCombine | `filename_prefix` | `ep05/anim/shot01` |

## Frame counts

`seconds × 16fps`: 4s=64f, 5s=80f, 7s=112f, 15s=245f.

## Pitfalls

- n8n flat workflow from `workflow_history` may have `{{ $json.xxx }}` template expressions — don't use it directly
- The ComfyUI history `prompt` field is a **list**, not a dict — `prompt[2]` is the workflow
- Always verify the template with one test shot before submitting all 8
