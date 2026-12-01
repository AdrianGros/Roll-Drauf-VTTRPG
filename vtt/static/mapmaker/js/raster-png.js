// Exact PNG serialization of an immutable raster snapshot canvas (FV18).
//
// The PNG carries the canvas's standard 8-bit sRGB getImageData RGBA values unchanged:
// signature, IHDR (8-bit RGBA, colour type 6, not interlaced), sRGB (rendering intent 0),
// one zlib datastream split over IDAT chunks, IEND. Pixels are read in row groups of at
// most READBACK_BYTES of RGBA, every scanline gets filter byte 0 (None), and the groups go
// through the browser's CompressionStream("deflate") (zlib envelope, not deflate-raw) with
// backpressure while the compressed output is consumed concurrently. No second full-map raw
// buffer, no decoder, no dependency, no fallback to the native canvas encoder.
//
// Failures reject with short machine codes; document.js reports every failure with its
// existing user-facing message.

const READBACK_BYTES = 1 << 20;
const IDAT_BYTES = 1 << 16;
const SIGNATURE = Uint8Array.of(0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a);
const IDAT = Uint8Array.of(0x49, 0x44, 0x41, 0x54);

const table = new Uint32Array(256);
for (let n = 0; n < 256; n += 1) {
    let c = n;
    for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    table[n] = c >>> 0;
}

function crcUpdate(crc, bytes) {
    for (let i = 0; i < bytes.length; i += 1) crc = table[(crc ^ bytes[i]) & 0xff] ^ (crc >>> 8);
    return crc;
}

function crcBytes(crc) {
    const out = new Uint8Array(4);
    new DataView(out.buffer).setUint32(0, (crc ^ 0xffffffff) >>> 0);
    return out;
}

function typeBytes(type) {
    return Uint8Array.from(type, (char) => char.charCodeAt(0));
}

/** One complete chunk: big-endian length, type, data, CRC32 over type + data. */
function chunk(type, data) {
    const out = new Uint8Array(8 + data.length);
    new DataView(out.buffer).setUint32(0, data.length);
    out.set(typeBytes(type), 4);
    out.set(data, 8);
    return [out, crcBytes(crcUpdate(0xffffffff, out.subarray(4)))];
}

/** PNG parts for a Blob; compressed output is framed into IDAT chunks of about IDAT_BYTES. */
class PngParts {
    constructor(width, height) {
        const header = new Uint8Array(13);
        const view = new DataView(header.buffer);
        view.setUint32(0, width);
        view.setUint32(4, height);
        header.set([8, 6, 0, 0, 0], 8); // bit depth 8, RGBA, deflate, filter method 0, no interlace
        this.parts = [SIGNATURE, ...chunk("IHDR", header), ...chunk("sRGB", Uint8Array.of(0))];
        this.pending = [];
        this.pendingBytes = 0;
        this.idatBytes = 0;
    }

    add(bytes) {
        if (!(bytes instanceof Uint8Array)) throw new TypeError("raster-png-stream");
        if (!bytes.length) return;
        this.pending.push(bytes);
        this.pendingBytes += bytes.length;
        if (this.pendingBytes >= IDAT_BYTES) this.flush();
    }

    flush() {
        if (!this.pendingBytes) return;
        const head = new Uint8Array(8);
        new DataView(head.buffer).setUint32(0, this.pendingBytes);
        head.set(IDAT, 4);
        let crc = crcUpdate(0xffffffff, IDAT);
        for (const part of this.pending) crc = crcUpdate(crc, part);
        this.parts.push(head, ...this.pending, crcBytes(crc));
        this.idatBytes += this.pendingBytes;
        this.pending = [];
        this.pendingBytes = 0;
    }

    finish() {
        this.flush();
        if (!this.idatBytes) throw new TypeError("raster-png-stream");
        this.parts.push(...chunk("IEND", new Uint8Array(0)));
        return new Blob(this.parts, { type: "image/png" });
    }
}

function checkedSize(canvas, limits) {
    const { maxSide, maxPixels } = limits || {};
    if (!Number.isInteger(maxSide) || maxSide < 1 || !Number.isInteger(maxPixels) || maxPixels < 1) {
        throw new TypeError("raster-png-limits");
    }
    const width = canvas ? canvas.width : NaN;
    const height = canvas ? canvas.height : NaN;
    if (!Number.isInteger(width) || !Number.isInteger(height) || width < 1 || height < 1
        || width > maxSide || height > maxSide || width * height > maxPixels) {
        throw new RangeError("raster-png-size");
    }
    return { width, height };
}

/** Rows [y, y + rows) as filter-0 scanlines; the RGBA readback is at most READBACK_BYTES. */
function filteredRows(ctx, y, width, rows) {
    const stride = width * 4;
    const image = ctx.getImageData(0, y, width, rows);
    const pixels = image.data;
    if (!(pixels instanceof Uint8ClampedArray) || pixels.length !== stride * rows
        || (image.colorSpace !== undefined && image.colorSpace !== "srgb")) {
        throw new TypeError("raster-png-readback");
    }
    const source = new Uint8Array(pixels.buffer, pixels.byteOffset, pixels.length);
    const out = new Uint8Array(rows * (stride + 1)); // each scanline starts with filter byte 0
    for (let row = 0; row < rows; row += 1) {
        out.set(source.subarray(row * stride, row * stride + stride), row * (stride + 1) + 1);
    }
    return out;
}

/**
 * Exact PNG Blob of a canvas snapshot. `limits` = {maxSide, maxPixels}: the caller's existing
 * raster limits; a missing, zero or oversized canvas rejects before any pixel is read.
 */
export async function encodeRasterPng(canvas, limits) {
    const { width, height } = checkedSize(canvas, limits);
    if (typeof CompressionStream !== "function") throw new TypeError("raster-png-compression");
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new TypeError("raster-png-context");
    const rowsPerGroup = Math.max(1, Math.floor(READBACK_BYTES / (width * 4)));
    const png = new PngParts(width, height);
    const stream = new CompressionStream("deflate");
    const writer = stream.writable.getWriter();
    const reader = stream.readable.getReader();
    // One readback group in flight: each write waits until the compressor has taken it.
    const producing = (async () => {
        for (let y = 0; y < height; y += rowsPerGroup) {
            await writer.write(filteredRows(ctx, y, width, Math.min(rowsPerGroup, height - y)));
        }
        await writer.close();
    })();
    const consuming = (async () => {
        for (;;) {
            const { done, value } = await reader.read();
            if (done) return;
            png.add(value);
        }
    })();
    try {
        await Promise.all([producing, consuming]);
        return png.finish();
    } catch (error) {
        // Cancelling the readable errors the writable and releases a write held by
        // backpressure; both sides settle before the locks go, so nothing is left waiting.
        await Promise.allSettled([reader.cancel(error), writer.abort(error)]);
        await Promise.allSettled([producing, consuming]);
        throw error;
    } finally {
        reader.releaseLock();
        writer.releaseLock();
    }
}
