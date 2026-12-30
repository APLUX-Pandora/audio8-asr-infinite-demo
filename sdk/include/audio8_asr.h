/*
 * audio8_asr.h - C ABI of libaudio8_asr.so for Audio8-ASR-Infinite streaming ASR on Qualcomm NPUs.
 * The library targets Linux AArch64 and executes encrypted .pnpu model packages on the PNPU backend.
 * Verify complete model files against the published SHA-256 checksums when downloading,
 * installing or updating them. See docs/MODEL_SETUP.md.
 *
 * The engine implements the model's streaming protocol (one text token per audio clock):
 * audio windowing, log-mel, audio encoder + projector (NPU), language model (NPU),
 * KV / position management, rolling context, greedy decoding with optional hotword bias,
 * and zero-reload dynamic clock_ms (80 / 160 ms) switching.
 *
 * Typical use:
 *   a8_options o; a8_default_options(&o); o.clock_ms = 160; o.lang = A8_LANG_ZH;
 *   a8_engine *e = NULL;
 *   a8_create_pnpu_with_runtime(model_file, mmproj_file, &o, NULL, &e);
 *   a8_begin_request_clock(e, A8_LANG_ZH, 0, 160);
 *   while (have_audio) { a8_feed(e, pcm, n); n_tok = a8_read_tokens(e, toks, cap); ... }
 *   a8_finish(e, -1); a8_read_tokens(...);
 *   a8_destroy_owned(&e);
 *
 * Feeding is chunk-invariant: the same audio fed in any chunking gives the same tokens.
 * One engine is not thread-safe; use it from one thread at a time.
 */
#ifndef AUDIO8_ASR_H
#define AUDIO8_ASR_H

#include <stdint.h>
#include "pandora_runtime.h"

#ifdef __cplusplus
extern "C" {
#endif

#define A8_VERSION "2.0.0"

#if defined(__GNUC__)
#define A8_API __attribute__((visibility("default")))
#else
#define A8_API
#endif

/* return codes (>= 0 = success) */
#define A8_OK 0
#define A8_ERR_ARG -1         /* bad argument */
#define A8_ERR_MODEL -2       /* model file missing, invalid, or unencrypted */
#define A8_ERR_NPU -3         /* NPU / LMS backend failure */
#define A8_ERR_FULL -4        /* LM KV full (only with roll_s = 0): drain queued tokens and call a8_reset */
#define A8_ERR_STATE -5       /* call not valid in the current state (e.g. a8_feed after a8_finish) */
#define A8_ERR_INTERNAL -6    /* unexpected failure inside the library (e.g. out of memory) */
#define A8_ERR_UNSUPPORTED -7 /* unsupported option, device, or clock_ms */

#define A8_LANG_ZH 0
#define A8_LANG_EN 1
#define A8_EOT_HORIZONS 4
#define A8_EOT_CLASSES 8

typedef struct a8_engine a8_engine;

typedef struct {
    int clock_ms;        /* default audio clock: 160 (default), 80 ms, or 0 for default (160 ms) */
    int lang;            /* A8_LANG_ZH / A8_LANG_EN */
    double roll_s;       /* LM rolling context in seconds (default 28.8); 0 disables rolling */
    int stable_rows;     /* retained rows on trim; -1 = default */
    int semantic_vad;    /* 1 = enabled (default), 0 = off */
    double replay_max_s; /* audio cache window for a8_soft_reset (default 10 s) */
} a8_options;

typedef struct {
    int32_t id;        /* token id; EOS is never emitted */
    int32_t is_text;   /* 0 for control tokens (no text), 1 otherwise */
    float audio_t;     /* end of the audio clock behind this token, seconds from session start */
    float eot[A8_EOT_HORIZONS];
} a8_token;

typedef struct {
    int sampling_rate;          /* 16000 */
    int samples_per_token;      /* one clock: 1280 at 80 ms, 2560 at 160 ms */
    int clock_ms, lang;
    float eot_horizons_s[A8_EOT_HORIZONS];
    int num_delay_tokens;       /* model delay in clocks */
    int streaming_pad_id;       /* control token ID for silence/padding */
    int default_tail_tokens;    /* a8_finish(e, -1) appends this many silent clocks */
    double roll_s;              /* LM rolling context in use (0 = off) */
} a8_info;

typedef struct {
    double audio_fed_s;         /* real audio fed in this session */
    int64_t n_tokens;           /* tokens emitted in this session */
    int64_t lm_pos;             /* absolute LM position of the next row */
    int32_t lm_trims;           /* rolling trims so far */
    int32_t soft_resets;        /* a8_soft_reset calls in this session */
    /* cumulative ms in this session, per stage */
    double ms_mel, ms_tower_prep, ms_tower_npu, ms_tower_post, ms_projector_npu, ms_lm_prep, ms_lm_npu, ms_lm_post;
} a8_stats;

A8_API const char *a8_version(void);
A8_API void a8_default_options(a8_options *opt);

/* Load an encrypted .pnpu model + audio mmproj on the PNPU backend.
 * Both model_file and mmproj_file must be encrypted .pnpu packages.
 * opt->clock_ms selects the default clock (160 or 80; 0 defaults to 160).
 * NULL runtime selects a new default runtime. Negative A8_ERR_* codes use a8_create_error(). */
A8_API int a8_create_pnpu_with_runtime(const char *model_file, const char *mmproj_file,
                                       const a8_options *opt, pandora_runtime_t *runtime,
                                       a8_engine **out);

/* Load an encrypted .pnpu model + audio mmproj with explicit parallel load thread count
 * (load_threads: 3 for async parallel init, 1 for serial init, 0 for default 3).
 * NULL runtime selects a new default runtime. Negative A8_ERR_* codes use a8_create_error(). */
A8_API int a8_create_pnpu_with_runtime_ex(const char *model_file, const char *mmproj_file,
                                          const a8_options *opt, pandora_runtime_t *runtime,
                                          int load_threads, a8_engine **out);

/* Success clears the slot; destroying an empty slot succeeds.
 * Fork misuse returns A8_ERR_STATE and preserves the slot. */
A8_API int a8_destroy_owned(a8_engine **out);
A8_API const char *a8_create_error(void);   /* last create failure (thread-local) */
A8_API void a8_destroy(a8_engine *e);

A8_API int a8_get_info(a8_engine *e, a8_info *info);
A8_API const char *a8_last_error(a8_engine *e);

/* New session: KV reset, positions and time restart, token queue cleared. */
A8_API int a8_reset(a8_engine *e);

/* Begin one exclusive request without reloading weights. max_new_tokens=0
 * uses the continuous model's native unlimited-clock policy. lang is A8_LANG_ZH or A8_LANG_EN. */
A8_API int a8_begin_request(a8_engine *e, int lang, int64_t max_new_tokens);

/* Begin one exclusive request with an explicit audio clock (80 or 160 ms, or 0 for default).
 * Switches clock_ms dynamically without reloading weights. */
A8_API int a8_begin_request_clock(a8_engine *e, int lang, int64_t max_new_tokens, int clock_ms);

/* 0 running, 1 normal EOF/drain, 2 generation cap; negative on API error or a failed request. */
A8_API int a8_request_state(a8_engine *e);

/* Finite final audio plus EOF/tail in one operation; preserves exact-cap normal completion. */
A8_API int a8_finish_audio(a8_engine *e, const float *pcm, int n, int tail_tokens);

/* Optional decode-time token-prefix bias, disabled by default. Call after create/reset,
   before feeding any audio. words_json is a JSON array of UTF-8 strings; [] disables.
   tokenizer_path is unused (the tokenizer is loaded from the .pnpu package) and may be NULL.
   top_k: 0 = no gate, otherwise 1..vocabulary size. Boosts are finite logit units in [0,100].
   Limits: 256 words, 1024 bytes/word, 65536 bytes total JSON. */
A8_API int a8_set_hotwords(a8_engine *e, const char *tokenizer_path, const char *words_json,
                           int top_k, float start_boost, float continuation_boost);

/* Append n mono float samples (16 kHz, finite) and run every clock they complete. */
A8_API int a8_feed(a8_engine *e, const float *pcm, int n);

/* End of input: append tail_tokens clocks of silence (-1 = default: 17 at 80 ms, 14 at 160 ms). */
A8_API int a8_finish(a8_engine *e, int tail_tokens);

/* Pop up to cap queued tokens (oldest first). Returns how many were written. */
A8_API int a8_read_tokens(a8_engine *e, a8_token *out, int cap);

/* UTF-8 bytes of a token (0 bytes for control tokens). */
A8_API int a8_token_bytes(a8_engine *e, int32_t id, char *buf, int cap);

/* Reset LM KV state cleanly during an active session. */
A8_API int a8_soft_reset(a8_engine *e, double replay_from_s);

/* Semantic VAD output buffer (zero-filled on PNPU). */
A8_API int a8_eot_probs(a8_engine *e, float out[A8_EOT_HORIZONS][A8_EOT_CLASSES]);

A8_API int a8_get_stats(a8_engine *e, a8_stats *st);

#ifdef __cplusplus
}
#endif

#endif /* AUDIO8_ASR_H */
