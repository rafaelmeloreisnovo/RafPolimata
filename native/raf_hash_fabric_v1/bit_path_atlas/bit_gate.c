/* Bit-path primitive. Caller owns distinct output and trace storage.
 * Width 1..32; little-endian bit numbering, modulo 2^width arithmetic.
 * No I/O, heap, libc, syscall or clock. Not a physical circuit model.
 * Trace is a logical full-adder expansion, not a CPU gate topology.
 * Rights for new material pending scoped owner review.
 */
typedef __UINT32_TYPE__ u32;
typedef __UINT8_TYPE__ u8;
/* Rows: a_bit, b_bit, carry_in, carry_out, result_bit, source_index.
 * For ROR b/carry fields are inapplicable (255), not zero.
 * For XOR carry fields are inapplicable (255).
 * For ADD/XOR source_index denotes the matching input bit index.
 * op: 1 ADD, 2 XOR, 3 ROR. Returns 0 OK, 1 invalid without mutation.
 */
u32 raf_atlas_word(u32 op, u32 width, u32 a, u32 b, u8 *rows,
                   u32 row_capacity, u32 *out) {
    if (!rows || !out || width < 1u || width > 32u ||
        row_capacity < width || op < 1u || op > 3u ||
        (op == 3u && b >= width)) return 1u;
    u32 result = 0u, carry = 0u;
    for (u32 i = 0u; i < width; ++i) {
        u32 src = op == 3u ? (i + b >= width ? i + b - width : i + b) : i;
        u32 x = (a >> src) & 1u;
        u32 y = op == 3u ? 255u : (b >> i) & 1u;
        u32 ci = op == 1u ? carry : 255u;
        u32 z, co = 255u;
        if (op == 1u) {
            z = x ^ y ^ carry;
            co = (x & y) | ((x ^ y) & carry);
            carry = co;
        } else if (op == 2u) z = x ^ y;
        else z = x;
        result |= z << i;
        u8 *r = rows + 6u*i;
        r[0]=(u8)x; r[1]=(u8)y; r[2]=(u8)ci;
        r[3]=(u8)co; r[4]=(u8)z; r[5]=(u8)src;
    }
    *out = result;
    return 0u;
}
