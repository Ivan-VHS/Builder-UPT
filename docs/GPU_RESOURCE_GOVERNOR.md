# GPU-aware resource governor

Builder-UPT accepts optional vendor-neutral accelerator readings as inputs to
its existing side-effect-free runtime policy. It does not probe hardware,
launch GPU work, install drivers or change device settings.

Supply utilization and VRAM utilization measured by the local vendor tool:

~~~sh
builder-upt runtime --cpu-percent 30 --memory-percent 40 --io-wait-percent 5 \
  --gpu-percent 82 --gpu-memory-percent 76 --gpu-vendor nvidia --limit 8
~~~

Use `--gpu-vendor amd` with readings from AMD SMI. Unsupported counters must
be omitted, not filled with estimates. NVIDIA and AMD telemetry use the same
0..100 input contract; the policy does not assume CUDA and HIP are compatible.

The hottest observed CPU, host-memory, I/O-wait, GPU-utilization or VRAM
utilization band determines the existing deterministic worker ceiling. The
result is a recommendation only: `execution_started` remains false and build
commands are never started by the runtime governor.

Do not feed this input directly from a privileged kernel driver. The caller is
responsible for sourcing local read-only measurements and preserving their
capture time and provenance.
