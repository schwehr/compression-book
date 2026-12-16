# Fact-check report: batch07-ch32-36 (post-v1.0 pass)

## 1. Scope

Files reviewed and edited (with their paired `.bibtex` files):

- `book/chapters/ch32-cpu-simd-offloads.qmd`
- `book/chapters/ch33-gpu-compression.qmd`
- `book/chapters/ch34-fpga-asic-silicon.qmd`
- `book/chapters/ch35-corruption-truncation-fec.qmd`
- `book/chapters/ch36-security-vulnerabilities.qmd`

How thoroughly:

- **Chapter 36**: read in full. All 17 CVE records were fetched from both the NVD CVE API 2.0 and the MITRE CVE API and compared field by field (id, product, affected versions, class, publication date). The Project Zero post, Fifield's zip-bomb page, and the Pillow source were fetched. `code/ch36` was run.
- **Chapter 35**: read in full. Every number quoted from `bench/results/corruption_matrix.parquet` was recomputed with pandas, and `bench/probes/corruption.py`, `bench/harness/runner.py`, and the codec adapters were read to see what each fault and codec actually did. RFC 5510, RFC 6330, RFC 8878, CCSDS 131.0-B-5, and the Zarr sharding spec were fetched. All arithmetic was recomputed.
- **Chapter 32**: read in full. `code/ch32` was run (ratios reproduce exactly; throughputs are within about 20% of the printed table on this machine). The four `bench_results.parquet` figures were recomputed. `qatlib`, QAT ZSTD Plugin, `power-gzip`, RFC 8878, and the HTJ2K white paper were fetched.
- **Chapter 33**: read in full. `code/ch33` was run (all quoted outputs reproduce). NVIDIA nvCOMP and H200 pages, the cuSZ abstract, and the KTX 2.0 specification were fetched. Texture-format arithmetic was recomputed.
- **Chapter 34**: read in full. `code/ch34` was run (all quoted outputs reproduce). All five DOIs were checked against Crossref. CCSDS 122.0-B-2, ECMA-321, the LTO-9 page, and the Vitis benchmark page were fetched.

Not done, stated plainly:

- The Horowitz ISSCC 2014 paper, the SHyLoC 2.0 paper, and the Tsigkanos paper are behind publisher pages I could not read. Their bibliographic data is confirmed through Crossref, but the numbers and architecture details attributed to them are checked only against my recollection (see section 4).
- The NVD HTML pages are now a JavaScript application behind a bot check, so I used the official NVD API JSON instead of the pages the `.bibtex` entries link to.
- All nine DOIs and all repository URLs in the five `.bibtex` files resolve. I did not re-verify the year fields of the "living" repository entries.

## 2. Changes made

Line numbers refer to the files after editing.

### Chapter 36

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch36 `.bibtex` `ch36_p0_forcedentry` | URL `.../a-deep-dive-into-an-nso-zero-click.html` | URL returns 404; the slug has no `an-` | `curl` gives 404 for the old URL and 200 for `https://googleprojectzero.blogspot.com/2021/12/a-deep-dive-into-nso-zero-click.html` (redirects to `projectzero.google`) | Corrected URL |
| ch36:106 | `CVE-2019-17545` published `2019-10-13` | NVD API `published` is `2019-10-14T02:15:11` and MITRE `datePublished` is `2019-10-14T01:07:41Z` | `https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2019-17545`, `https://cveawg.mitre.org/api/cve/CVE-2019-17545` | `2019-10-14`; caption (line 111) now says dates are the UTC date of the NVD API `published` field |
| ch36:102 | `libpng` (`0.90`--`1.6.x`) | NVD lists 0.90 through 0.99, 1.0.x before 1.0.66, 1.1.x/1.2.x before 1.2.56, 1.3.x/1.4.x before 1.4.19, 1.5.x before 1.5.26. No 1.6.x | NVD API record for `CVE-2015-8540` | "`0.90` up to the fixes in `1.0.66`, `1.2.56`, `1.4.19`, `1.5.26`"; notes that `pngwutil.c` is the chunk-writing code |
| ch36:130 | `png_check_keyword()` underflow "reading or writing prior heap memory", triggered "on header ingest" | NVD says out-of-bounds read only, and the function is in the write utilities, so the exposure is applications that write a keyword from untrusted input | Same NVD record (`pngwutil.c`, "triggers an out-of-bounds read") | Rewritten to an out-of-bounds read on the write path; the "every malformed packet triggers ... on header ingest" sentence was softened |
| ch36:89 | 17 records "across seven core raster and array ecosystems" | The table has eight code bases | Count of the table | "eight raster and array code bases" with the list |
| ch36:100, 119 | `CVE-2020-27845` "DoS via crafted JP2K"; item 3 said `opj_decompress.c` "caused ... double-frees" | NVD: the flaw is reached through "conversion/encoding functionality"; `CVE-2020-15389` is a use-after-free with a possible double-free when a directory mixes valid and invalid files | NVD API records | Table impact and taxonomy item 3 reworded to match |
| ch36:119 | `CVE-2021-3575`: detailed mechanism ("odd widths/heights or precinct subbands misaligned the 2x upsampling loop") | Not in the NVD record; I found no primary source for that mechanism | NVD API record | Replaced with what the record states, plus the general lesson |
| ch36:103 | `CVE-2024-11403` "in JPEG decoder" | The record says the JPEG decoder used by the JPEG XL *encoder* for JPEG recompression | NVD API record | Table cell clarified |
| ch36:97, 118 | `cpstriptotile()`; listed under integer overflows | Function is `cpStripToTile`; the record is a heap-based buffer overflow (CWE-787) | NVD API record for `CVE-2023-6228` | Case fixed and the class stated |
| ch36:122 | FORCEDENTRY: "integer overflow in JBIG2 page/segment dimension calculation"; "generic-region refinement and symbol-compositing"; "NAND-gate virtual machine ... without invoking a single JIT page or native ROP gadget until sandbox escape" | Project Zero: the overflow is in summing referenced-segment symbol counts (`numSyms`); the operators are the refinement combination operators; the JIT/ROP statement is not in the post | Project Zero post (fetched) | Rewritten to follow the post: `numSyms` overflow, unbounded `JBIG2Bitmap`, AND/OR/XOR/XNOR, "over 70,000 segment commands", registers plus 64-bit adder and comparator, bootstrapping of the sandbox escape |
| ch36:139 | "Apple CoreGraphics sniffed magic bytes" | The post says ImageIO guesses the format | Project Zero post | "ImageIO ... then handed the PDF to CoreGraphics" |
| ch36:136, 181 | `gdal.Open()` with `allowed_drivers=[...]`; "XML-based VRT, WMS, KML, and GML parsers backed by libexpat" | `allowed_drivers` is a parameter of `gdal.OpenEx()`, not `gdal.Open()`. VRT and WMS are parsed by GDAL's own XML parser; the Expat-backed readers are OGR vector drivers (`ogr_expat.cpp`, as the CVE text says) | NVD record names `ogr/ogr_expat.cpp`; GDAL API (domain knowledge, not fetched) | Paragraph rewritten around `gdal.OpenEx(..., allowed_drivers=[...])` and the raster/vector split |
| ch36:163 | TIFF bomb: 10,000 tile pointers "consumes ~1 KB on disk" | Two 10,000-entry arrays at 4 bytes each are 80 kB by themselves | Arithmetic | "roughly `80 kB` on disk, almost all of it the two ... arrays" |
| ch36:181 | Browser adoption of `jxl-rs` "after `CVE-2024-11403`/`11498`" | Causal claim with no source | None found | Reworded to the memory-safety argument without the causal claim |
| ch36:67 | "`SIZ` box" | `SIZ` is a marker segment | ITU-T T.800 terminology | "`SIZ` marker segment" |

### Chapter 35

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch35:91, 168, table rows 83 | RMSE spikes come from "IEEE-754 `float32` exponent bits", "`1e6`--`1e38` magnitude spikes" | The corruption matrix has no floating-point dataset. The spikes are on `sci_int32_grid` (values within plus or minus 1e8) and `sci_uint32_grid` (5e5 to 2.5e6) | `d.dataset_id.unique()`; `np.load(...sci_int32_grid.npy)` gives `int32`, min -100000000, max 100000000; `bench/corpus/make_domain_datasets.py:215-217` | Rewritten for 32-bit integer grids; per-dataset values given (`72,793.50` and `730.39` for `htj2k` `truncate_50`; about `934k` for `blosc2`) |
| ch35:91, 128 | `blosc2` on `drop_chunk` "`466k--934k`" | `466k` is the midpoint of two trials (933,969 and 3.08), not a range | `d.query("codec=='blosc2_zstd_bitshuffle' and pixels_recovered_pct>0")` | Explained; "near `934k`" |
| ch35:6, 15, 79, 80, 128, 213 | `Blosc2` and `JPEG XL` are "fail-closed `CRC32`" / "container checksum" decoders | Neither artifact had a payload checksum. `blosc2` returned an array for 6 of 55 corrupted inputs (two with RMSE near 934k); `jxl_modular` for 1 of 55 | Row-level query above; `(s.exit_status!=0).sum()` gives 49/55 and 54/55; adapters in `bench/codecs/scientific_nd.py` and `image_codecs.py` | Abstract, intuition bullet, both table rows, the anatomy paragraph, and the takeaway now say "fail-closed on most faults, through decode errors, no payload checksum" |
| ch35:39-43, 120, 143, 213-215 | Progressive JPEG is "`11x`" (`truncate_50`) and "`11.6x`" (`truncate_25`) better than baseline | The baseline figures (68.15, 79.31) are medians over two images; `jpeg1_progressive` ran on one image only (and with 4:2:0 chroma). On the shared image the ratios are 48.30/6.155 = 7.8 and 53.05/6.81 = 7.8 | `d.query("codec=='jpeg1_444' and fault_type=='truncate_50' and dataset_id=='rs_ortho_rgb_uint8_512'")` gives 48.3015; `truncate_25` gives 53.0465; `image_codecs.py:870-872` | "`7.8x`" on the same image; three new `bench:query` lines; notes that 6.08 of the 6.155 is ordinary quality-85 coding error |
| ch35:16, 45, 124 | "`512 x 512` GeoTIFF tile" | Both TIFF adapters default to 256-pixel blocks | `bench/codecs/tiff_gdal.py:251-252, 521` | "`256 x 256`" |
| ch35:124, 91 | "dropping `10%` of tiles ... replacing missing tiles cleanly with `NoData`"; COG does better "because COG pre-orders overviews and tiles" | `drop_chunk` zeroes 4,096-byte blocks of the file, not tiles; missing tiles are zero-filled by the harness; the cause of the COG/GTiff gap is not measured | `bench/probes/corruption.py` (`inject_dropped_blocks`), `tiff_gdal.py:425-468` | Reworded; the COG explanation is now labelled a hypothesis |
| ch35:47, 128 | Zarr silent fill happens "unless client verification audits shard `crc32c` indexes"; "missing chunks" | The fault deletes whole shard files; a missing key reads as fill value and no checksum is involved | `inject_dropped_directory_chunks`; `containers.py:345-380`; Zarr sharding spec (fetched) | Reworded; advice is to compare stored keys with the chunk grid |
| ch35:126 | `htj2k` spike explained by "unguarded integer/scaled telemetry streams"; JP2K layers "cleanly drop high-frequency refinement bits" | Vague and not what was measured. `jp2k_53_lrcp` returned 0% at all six truncation levels | Pivot of `pixels_recovered_pct` by codec and fault | Rewritten with the measured behaviour of both decoders |
| ch35:62 | "systematic Cauchy Reed-Solomon ... (`RFC 5510`)" | RFC 5510 specifies a Vandermonde construction | RFC 5510 section 8 (fetched; polynomial `1+x^2+x^3+x^4+x^8` confirmed) | States that the RFC is Vandermonde and the demo is Cauchy |
| ch35:63 | "`CCSDS 131.0-B-5 §12`", interleaving depth `{1..8}`, Turbo `k in {1784..8920}`, LDPC `r=7/8` at `k=7136` | Reed-Solomon is section 4, Turbo 6, LDPC 7; allowed depths are 1, 2, 3, 4, 5, 8; the code is (8160, 7136) at rate 223/255 | `https://public.ccsds.org/Pubs/131x0b5.pdf` (sections 4.3.5.1, 6, 7.3) | Corrected |
| ch35:133 | `(1 - 0.02)^1024` is about `1.05e-9` | It is 1.036e-9 | Python | `1.04e-9` |
| ch35:165 | "`ZSTD Seekable Format` (`RFC 8878`)" | The seekable format is not in RFC 8878 | RFC 8878 text (fetched) | Described as a `contrib/` convention of the reference implementation |
| ch35:190 | "`zstd --check` / default `ZSTD_c_checksumFlag=1`" | The library default is 0; only the command-line tool defaults to writing the checksum | `zstd.h`: "`ZSTD_c_checksumFlag=201 ... (default:0)`" | Corrected |
| ch35:149 | `SEGMARK` appended "at the end of every coding pass" | The segmentation symbol is coded at the end of each bit-plane's cleanup pass | ITU-T T.800 (domain knowledge, not re-fetched) | Reworded |
| ch35:99, 168 | "`> 10 GB/s` in `Intel ISA-L`", "`CRC32` instruction at `> 20 GB/s`" | Unsourced hardware throughput figures | No source | Numbers removed |
| ch35:37, 126 | "Pillow returns ..." / "uniform gray (`128`)" | The adapter decodes with `libjpeg-turbo` through `imagecodecs`; the fill value was not checked | `image_codecs.py` decode path | Reworded |
| ch35:143 | Progressive JPEG costs "~`2%--5%` compression overhead" | Progressive files are usually slightly smaller; the cost is decoder memory and CPU | Domain knowledge | Reworded without a number |
| ch35:214 | "A single flipped bit in TIFF IFDs ... bricks entire archives" under `bitflip_header -> 0%` | Both TIFF codecs scored 100% on `bitflip_header` | `d[d.fault_type=='bitflip_header'].groupby('codec')` | Now says which five codecs lost everything and which four survived |

### Chapter 32

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch32:20, 72, 80, 152 | Zstandard uses "`4`-stream interleaved `FSE`"; "Interleaved `ANS` (`Zstd`)" | The four streams are Huffman-coded literals; FSE codes the sequences with interleaved states | RFC 8878 sections 3.1.1.3.1 ("1 or 4 streams") and 3.1.1.3.2 | Corrected in four places; `XXH64` removed from the acceleration column |
| ch32:52 | 8 final states take "`16` bytes"; `11 + 16 = 27` bytes vs. "`~13` bytes un-interleaved"; `0.0039` and `0.00024` bytes/symbol | States lie in [2^16, 2^24), so 3 bytes each: 24 bytes, 35 total. `lanes=1` gives 14 + 3 = 17 bytes | Ran `rans_encode_interleaved` for lanes 1 to 16; state bit lengths 18 to 24; ideal length 14.9 bytes | Rewritten with the measured values; `0.0059` and `0.00037` bytes/symbol |
| ch32:158, 80 | `zlib-ng` beats `libdeflate` on decode because of "`AVX2` chunked `inflate_fast`" | The script calls `imagecodecs.deflate_decode(comp)` without `out=`. With `out=len(raw)` the same call ran at about 650 MB/s instead of about 270 MB/s here, faster than `zlib-ng` | Timed both calls on this machine with the script's data | Explanation replaced; no new number is printed in the chapter because the companion script does not produce it |
| ch32:88 | Heading puts `NEON` among vector-length-agnostic ISAs | NEON is fixed 128-bit | The table below it says so | Heading corrected |
| ch32:93 | "some AMD Zen 1/2 implementations split `256`-bit loads" | Zen 2 has full-width 256-bit datapaths; the split applies to first-generation Zen | Domain knowledge (not fetched) | "AMD's first-generation Zen cores execute `256`-bit operations as two `128`-bit halves" |
| ch32:105 | "Four structural barriers" | Three are listed | Count | "Three" |
| ch32:132, 139 | QAT executes "`DEFLATE`, `LZ4`, and `Zstandard`"; "`10–100+ GB/s`" | `qatlib` lists Deflate and lz4/lz4s generally and Z-Standard only for Gen 6 `6xxx` devices; on Gen 4 the QAT ZSTD Plugin offloads sequence production only. The throughput figure had no source | `qatlib` README; QAT-ZSTD-Plugin README (both fetched) | Rewritten with both citations; throughput figure removed; new entry `ch32_qat_zstd_plugin` |
| ch32:124 | HTJ2K "`5x–10x`" faster (`Literature-Synthesized`, no citation) | No citation | HTJ2K white paper section 1.1 (fetched) | Quotes the white paper (order of magnitude for the block coder, almost 10x end to end, about 30x lossless); new entry `ch32_htj2k_whitepaper` |
| ch32:113, 126, 133 | Byte shuffle "`20–50 GB/s` per core"; CRC "`> 10–30 GB/s`"; NX "tens of gigabytes per second per socket"; "AWS Nitro DPUs embed inline `LZ4`/`DEFLATE`" | Hardware figures without a primary citation | None found | Figures and the AWS claim removed |
| ch32:101, 178 | Gathers "stall on L1D bank conflicts" | No basis; gathers cost one load per lane | Domain knowledge | Reworded |
| ch32:152 | `T4/T1` decode near 1.0x because decode "already saturates local memory bandwidth" | Unsupported explanation | Paired medians 1.007, 0.979, 0.990 recomputed | Reworded; adds a `bench:query` for `1691.1` |
| ch32:123 | Huffman is the JPEG bottleneck "above ~80–90% quality" | Unsourced threshold | None | Threshold removed |

### Chapter 33

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch33:16 | HBM "`2,000–4,800 GB/s`", PCIe "`40x–100x` slower", no citation | Uncited; the ratio did not match the numbers given | NVIDIA H200 page: 4.8 TB/s, "1.4X more memory bandwidth" than H100 | Cited range 3.4 to 4.8 TB/s, ratio "roughly `70x–190x`", PCIe 4.0 x16 line rate 31.5 GB/s stated; new entry `ch33_nvidia_h200` |
| ch33:41, 97, 106, 149 | GPU decompression "regularly reaches `100–600+ GB/s`"; `Gdeflate` "hundreds of GB/s" | The only primary figure is "up to 600 GB/s ... for standard formats" on Blackwell's hardware Decompression Engine, not CUDA software decoding | `https://developer.nvidia.com/nvcomp` (fetched) | All four places now quote that statement; new entry `ch33_nvcomp_dev` |
| ch33:91, 98, 163 | cuSZ "`50–300+ GB/s`" | Not in the cited paper's abstract | arXiv 2007.09625 abstract: up to 370.1x and 13.1x over single- and multi-core SZ | Replaced with the paper's own figures |
| ch33:132-133 | "`ETC1S` + LZ (`Zstd`) ... followed by `Zstd` entropy coding"; "`~0.5–1.5 bpp`"; "`~1.5–4 dB` higher PSNR" | KTX scheme 1 is BasisLZ, which is not Zstandard; scheme 2 is Zstandard. The bpp and dB figures had no source | KTX 2.0 specification, supercompression scheme table (fetched) | Corrected; unsourced figures removed |
| ch33:125, 16 | ASTC "native across mobile/Apple/modern desktop GPUs" | Desktop NVIDIA and AMD GPUs generally do not decode ASTC in hardware (the chapter's own KTX2 paragraph assumes BC7 on desktop) | Domain knowledge (not fetched) | Corrected |
| ch33:100, 162 | nvJPEG "`8`-bit & `12`-bit"; hardware decoder on "`A100`/`H100`/`L40S`" | Could not confirm 12-bit or L40S | H200 specification lists "7 JPEG" decoders | "`8`-bit"; "`A100` and `H100`, for example" plus the cited H200 figure |
| ch33:84, 102 | Shared memory "`~19+ TB/s`"; "roughly twenty clock cycles"; GDS "`50%` less host DRAM traffic" | No source | None | Removed |

### Chapter 34

| file:line | Original claim | What was wrong | Evidence | New text (summary) |
| :--- | :--- | :--- | :--- | :--- |
| ch34:85 | Machairas and Kranitis implemented "`2D DWT` + ... `BPE`" "using strip-based rolling line buffers"; segments are "`16`-block"; "`B-2` ... extended the family to `Spectral` / `2D-S` coding"; integer DWT is "`CDF 5/3` style" | The paper is the 9/7M integer DWT only, 831 MSamples/s on XQRKU060. Segments have S blocks; gaggles have 16. Issue 2 adds modifications to support multispectral and hyperspectral compression. CCSDS 122.0 has a 9/7 float and a 9/7 integer DWT, no 5/3 | Crossref abstract for `10.3390/electronics9081234`; CCSDS 122.0-B-2 (fetched), section 4.1 and document control | Rewritten; new entry `ch34_ccsds122` |
| ch34:14, 72 | DRAM costs "`100x–1,000x`" more than arithmetic; "`1,000x` more"; "hundreds of on-chip additions" | Inconsistent with the chapter's own figures: 1,300 pJ / 0.1 pJ = 13,000 | Arithmetic on the values at line 69-70 | "two to four orders of magnitude"; "more than `10,000x`"; "about `20,000` `32`-bit additions" |
| ch34:102 | 4K60 10-bit 4:2:2 is "`~12 Gbps` (`SMPTE ST 2110`)" | Active picture is 3840 x 2160 x 60 x 20 = 9.95 Gbps; 12 Gbps is the 12G-SDI link rate | Arithmetic | Corrected |
| ch34:113, 122 | LTO "doubles tape cartridge capacity (`18 TB -> 45 TB`)"; "`1,000+ MB/s`"; compression named `LZ4`/`LZW`/`ALDC`/`DEFLATE` and "`LTO-DC`" | 45/18 is 2.5:1; the algorithm is SLDC (ECMA-321) | `https://www.lto.org/lto-9/` ("400 MB/s (native), 1,000 MB/s (2.5:1)"); ECMA-321 page | Corrected; new entries `ch34_lto9`, `ch34_ecma321` |
| ch34:117, 198 | One FPGA engine does "`2.4–4.8 GB/s`" | That is an arithmetic ceiling; AMD's own page reports 2 GB/s for GZip/Zlib compression kernels, 290 MB/s for one LZ4 streaming engine, 1.8 GB/s LZ4 decompression | Vitis data-compression benchmark page 2022.1 (fetched) | Ceiling labelled as such and the published figures added; new entry `ch34_vitis_bench` |
| ch34:83 | SHyLoC targets "`GR712RC`"; "`AMBA AXI4`/`AHB` streaming interfaces" | GR712RC is a LEON3 processor ASIC, not an FPGA target; interface detail not confirmed | Domain knowledge; paper not readable | Reworded to "standard `AMBA` bus interfaces" and FPGA examples only |
| ch34:104, 121 | "`AWS/Meta` transcode ASICs"; "Modern enterprise SSD controllers interpose" a compressor | No source for an AWS transcode ASIC; inline compression is not the norm for SSD controllers | None | "`Meta`"; "Compressing SSD controllers (a minority of drives ...)" |

## 3. Additions

- ch35:34: one paragraph defining each fault exactly as `bench/probes/corruption.py` implements it, the units of `recovered_rmse`, and the number of trials behind each cell. Source: the probe and runner code.
- ch35:41-43: three `bench:query` assertions for the like-for-like JPEG comparison. Source: `corruption_matrix.parquet`.
- ch35 table caption (line 88): note on native units, pooled dtypes, and zero-filled tiles.
- ch32:132: Zstandard support by QAT generation, with `ch32_qat_zstd_plugin`. Source: `qatlib` and QAT-ZSTD-Plugin READMEs.
- ch32:124: HTJ2K speed figures with `ch32_htj2k_whitepaper`.
- ch32:155: `bench:query` for the `blosc2_zstd_shuffle` figure that was quoted without one.
- ch33:16: PCIe 4.0 x16 line-rate ceiling (31.5 GB/s) next to the 25 GB/s planning figure.
- ch34:117: published Vitis kernel throughputs. ch34:122: SLDC and LTO-9 transfer rates. ch34:85: CCSDS 122.0 segment and gaggle structure.
- New `.bibtex` entries (all fetched, all with `url`): `ch32_htj2k_whitepaper`, `ch32_qat_zstd_plugin`, `ch33_nvcomp_dev`, `ch33_nvidia_h200`, `ch34_ecma321`, `ch34_lto9`, `ch34_vitis_bench`, `ch34_ccsds122`.

## 4. Unverified

Left in place, not confirmed against a primary source in this pass:

- **ch34:69-70, Horowitz energy figures** (0.03, 0.1, 0.9, 3.7 pJ; 10 to 20 pJ cache; 1.3 to 2.6 nJ DRAM). They match my recollection of the ISSCC 2014 table, but I could not open the paper.
- **ch34:83, Tsigkanos et al.**: the 3.3 Gbps figure is in the paper title; the "BIP scheduling and deep pipelining" description is not confirmed. Same for the SHyLoC 2.0 description beyond its title.
- **ch34:103-104**: AFBC/UBWC "`~40%–60%`" bandwidth saving, "near-`2:1`", and "`10x–50x`" ASIC energy efficiency are labelled `Literature-Synthesized` but carry no citation.
- **ch34:102**: JPEG XS latency "`~5–300 microseconds`" and "`~100 KiB`" of line buffers; plausible from line-time arithmetic, no source.
- **ch33:50**: NVLink-C2C "`450 GB/s`" has no citation.
- **ch33:16, 31**: the `~25 GB/s` PCIe 4.0 x16 sustained figure is a planning number, now described as such; it is not sourced.
- **ch33:131, 141**: "`100x–1,000x`" encode/decode asymmetry, "`10–500 ms` per texture", "`5x–20x` temporal compression".
- **ch33:100**: that the A100 and H100 carry a hardware JPEG decoder is from memory; only the H200 figure was fetched.
- **ch32:93, ch33:125**: the Zen and ASTC corrections rest on domain knowledge, not a fetched source.
- **ch32:44, 18**: "`5–8` clock cycles" per rANS symbol, "`~15–20` cycles" per mispredict.
- **ch32:124**: "`50%–75%` of CPU cycles" in the MQ coder, attributed to Chapter 16.
- **ch35:161**: unrecoverable-read-error rates (`10^-14` for "enterprise" HDD is the consumer-class figure; enterprise drives are usually specified at `10^-15`). No datasheet fetched, so left alone.
- **ch35:149**: JPWL predefined codes `RS(37, 32)` and `RS(160, 64)` match my recollection of T.810; the Recommendation was not fetched.
- **ch36:117, 128**: the `CVE-2023-4863` mechanism (VP8L two-level Huffman table overflow) is widely reported but is not in the NVD record that the sentence cites.
- **ch32 Table (line 66-72)**: the throughput column is the author's machine. My rerun gave 19.8/76.5/63.1/249.3/114.6 MB/s encode and 243.7/471.6/273.1/378.3/700.9 MB/s decode; ratios were identical.

## 5. Cross-batch

- **`BIBLIOGRAPHY.bib` must be rebuilt.** `tools/check_citations.py --require-primary-links` reports the eight new keys above as missing until `tools/build_bibliography.py` is run. The corrected Project Zero URL also needs to propagate.
- **`code/ch32/simd_rans_and_kernels.py`**: `imagecodecs.deflate_decode` is called without `out=`, which makes `libdeflate` decode look about 2.4 times slower than it is. The script should pass the size, and @tbl-ch32-local-deflate should then be regenerated. The printed line "`... 11 bytes + 8 states`" could also report the state bytes.
- **`bench/codecs/tiff_gdal.py` `partial_decode`** reads band 1 only into a 2-D array, so the three-band `rs_ortho_rgb_uint8_512` scores 0% on every TIFF fault where the full read fails (shape mismatch in `compute_recovery_metrics`). This pulls down the COG and GTiff medians in chapter 35 and in `figures/ch35/corruption_resilience.svg`.
- **Corruption suite design** (for the bench owner): one trial per cell; `jpeg1_progressive` is 4:2:0 and runs on one image while `jpeg1_444` runs on two; no floating-point dataset; `drop_chunk` always drops at least one block; Zarr drops whole shards.
- **`research/r-security-cves-zipbombs.md`** lines 34 and 68 repeat `cpstriptotile()` and the `libpng` "`1.6.x`" range. Appendix F should be checked for the same CVE table rows (`CVE-2019-17545` date, `CVE-2015-8540` versions).
- Other chapters that describe Zstandard as "4-stream FSE" or quote the "11x" progressive-JPEG figure from chapter 35 should be aligned (a grep of `book/` outside my batch found none).

## 6. Checked and correct

- **All 17 CVE ids** map to the stated library and vulnerability class (NVD API and MITRE API). Publication dates match for 16 of 17; the `2024-05-09` MITRE note for the two HDF5 CVEs is correct.
- ch36 arithmetic: `65,536 x 65,537 x 4 = 17,180,131,328`, wraps to `262,144`; 33-byte PNG header layout; `40 GB` header bomb; `277` bytes and `946.4x`; `4,144` bytes and `1012.1x` (script output). Pillow `MAX_IMAGE_PIXELS = 89,478,485`, warning above 1x and error above 2x (Pillow `Image.py`). Fifield: `42,374` to `5,461,307,620` bytes, 250 files, `zbxl.zip` 46 MB to 4.5 PB, DEFLATE limit 1032, 42.zip structure (bamsoftware.com). Wuffs interval arithmetic (`33025`, `32509`).
- ch35: codec, dataset, fault, and row counts (449, 10, 8, 11; 0 crashes); every cell of @tbl-ch35-matrix; the `jpeg1_444` and `jpeg1_progressive` truncation series; `cog_zstd` and `gtiff_zstd_9` recovery percentages; Zarr values. RFC 6330 failure bound at K'+2 (1 in 1,000,000). GF(2^8) polynomial `0x11D`. `P(X > 10)` for Bin(110, 0.02) is 1.42e-5. JPEG `DRI`/`RST` and JPEG 2000 `SOP`/`EPH` marker codes. Adam7 pass fractions. Zarr sharding index `crc32c`. Both DOIs (Crossref).
- ch32: rANS equations against `ryg_rans` conventions and the companion code; all speed-up ratios in the prose; compression ratios (rerun); SIMD table (SSSE3 `PSHUFB`, AVX2 gathers, BMI2, AVX-512 mask registers, VBMI/VBMI2, NEON `TBL`, SVE lengths and the Graviton 3/4 and A64FX widths, RVV `LMUL`); Highway API names; bench figures `2,432.4`, `1,691.1`, `3.28x`, `2.80x`, `2.73x`; exercise arithmetic; ZFP DOI.
- ch33: all script outputs (`41.67`, `43.67`, `62.50`, `0.265`, `0.5526`, `0.4474`, `8.59`); `83.33` and `750.0` thresholds; BC1 to BC7 and ASTC block sizes and rates; nvCOMP format list; cuSZ citation.
- ch34: line-buffer memory arithmetic (`64 KiB`/`64 MiB`, `128 KiB`/`256 MiB`, 7 line equivalents, `224 KiB`); `8K60` pixel rate; script outputs; all five DOIs with authors, volume, and pages (Crossref).
- Tool results: `tools/check_book.py` OK (59 files, 0 errors); `tools/check_xrefs.py` OK; `tools/check_bench_consistency.py` OK (228 assertions, 0 mismatches); `pytest code/ch32 ... code/ch36` 13 passed. Prose word counts after editing: 4465, 4241, 4243, 4911, 4521.
