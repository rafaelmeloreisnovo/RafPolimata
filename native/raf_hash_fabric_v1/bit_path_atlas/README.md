# RAF Bit Path Atlas V1 — bounded causal execution benchmark
Area: RAF Hash Fabric / low-level methods / evidence. Owner: low-level-methods-maintainer. State: RESEARCH / PASS_SCOPED_LOCAL / claim_allowed=false.
Canonical relation: ../README.md (Hash Fabric), ../../../freestanding/include/raf_fs_virtual_bit_fabric.h (abstract bit routing), ../../../Benchmark/evidence_garden/README.md (measurement receipts). No existing runtime or binary ABI is modified.

## Execution
From this directory, on a hosted Python 3.10+ / C11 development machine:
    python3 -m unittest -v test_atlas
    python3 test_bit_gate.py
    python3 atlas.py --size 64 --flip 0 --trace
    python3 atlas.py --size 1048576
The Python observer is hosted; bit_gate.c is the isolated C freestanding primitive. Trace is synthetic/public only, never capture secrets. Summary bounded to 1 MiB, full trace/flip bounded to 4 KiB. No automatic export. Not a production hash API.

## Mathematical/structural contract
L0 input/source locators -> L1 word DAG -> per-bit expansion -> L2 source identity -> L3 compiler/IR -> L4 dynamic ISA trace -> L5 microarchitecture model -> L6 physical measurements. The first two layers and per-bit replay exist; L3-L6 integration remains open. A bit is an information lineage, not a unique physical particle or wire. XOR depends on both operands; ADD has carry dependencies; ROR permutes bit indices. One-bit counterfactual masks show observed changes, not all possible dependencies. A logical operation count or longest DAG chain is not CPU instruction count or cycles. The word DAG deliberately excludes loads, stores, control, scheduling, initialization and output serialization from operation counts.
JSON events: [node_id, op, left_id, right_id_or_null, rotation_or_null, value, depth]. Sources: [node_id, value, input_byte_locator_or_null]; locator is [byte_offset, valid_bytes], null means not an input byte source. Bit rows: six bytes [a,b,carry_in,carry_out,result,source_index], 255=inapplicable. Caller owns distinct buffers. Invalid domain fails without mutation in C. Logical counters use explicit units; unknown physical metrics are null.

## Official comparison and routes
BLAKE3 spec: https://github.com/BLAKE3-team/BLAKE3-specs ; pinned comparison target https://github.com/BLAKE3-team/BLAKE3/tree/6aab490a26124663329dfd3961b8469f8fdb158b .
Readback of upstream c/blake3_portable.c, c/blake3_dispatch.c, c/blake3_avx512.c, c/blake3_neon.c confirmed same round structure; AVX512 uses vector rotate, NEON uses reversal/shifts/shuffle; compiled execution and instruction counts remain unmeasured. The 35 fixture digest prefixes originate from rafaelmeloreisnovo/BLAKE3@a5d22cc69ad5520df44754c528d97f2ae5651acb:test_vectors/test_vectors.json (blob f6da91792c6cdf5c6a0f6dad01803045bb204a68), upstream authors/terms unchanged. No third-party implementation copied into new code. Fixtures retain upstream provenance; no new license is imposed. New source rights review pending; parent PolyForm scope is explicit and not silently expanded.
Future ISA adapters: native disassembly and compiler IR for static topology, QEMU TCG executed instruction/memory traces for functional emulation, llvm-mca/gem5 for explicitly versioned models, hardware PMU/Evidence Garden for physical observations. Tools are optional external adapters, not L0 dependencies; no installation or run here. Do not compare timing from instrumentation with uninstrumented timing. QEMU emulates ISA/system behavior, not arbitrary exact hardware; model error and unavailable signals remain unknown.

## Gates and rollback
Test against golden vectors, graph replay, invalid inputs, C oracle, object symbol closure and then exact-HEAD integration. Distinct runs for trace and performance. Compare only same hash mode, input, outputs, ISA, flags, workload and provenance. Count dynamic instructions, loads/stores/bytes, branches, lane occupancy, register pressure, modeled critical path, measured cycles/byte and energy separately; normalize per byte or job, never sum incomparable units. Compare upstream scalar/ISA backends versus candidate with same compiler flags, then vary one factor at a time. Keep historical negatives; no global claim. No merge/release. Rollback by retaining isolated branch or a reviewed successor commit. See receipt.local.json.
