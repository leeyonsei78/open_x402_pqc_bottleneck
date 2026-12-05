/*
 * Same-process C benchmark for ECDSA-secp256k1 and liboqs signatures.
 *
 * The executable deliberately emits the common benchmark CSV schema.  It is
 * built and run in Linux Docker so the four rows use one C measurement layer;
 * no Python binding is involved in these timings.
 */
#define _POSIX_C_SOURCE 200809L

#include <oqs/oqs.h>

#include <openssl/ec.h>
#include <openssl/ecdsa.h>
#include <openssl/obj_mac.h>
#include <openssl/sha.h>

#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static const size_t DEFAULT_N = 1000;
static const size_t DEFAULT_WARMUP = 50;

static double now_us(void) {
    struct timespec value;
    clock_gettime(CLOCK_MONOTONIC, &value);
    return (double)value.tv_sec * 1000000.0 +
           (double)value.tv_nsec / 1000.0;
}

static int compare_double(const void *left, const void *right) {
    const double a = *(const double *)left;
    const double b = *(const double *)right;
    return (a > b) - (a < b);
}

static double percentile(const double *values, size_t n, double fraction) {
    double position = (double)(n - 1) * fraction;
    size_t lower = (size_t)position;
    size_t upper = lower + 1 < n ? lower + 1 : lower;
    double weight = position - (double)lower;
    return values[lower] + (values[upper] - values[lower]) * weight;
}

static void print_row(
    const char *scheme,
    const char *op,
    const double *samples,
    size_t n,
    size_t signature_bytes,
    size_t public_key_bytes,
    size_t verify_ok
) {
    double *ordered = malloc(n * sizeof(double));
    if (ordered == NULL) {
        fprintf(stderr, "allocation failed while summarizing %s/%s\n", scheme, op);
        exit(EXIT_FAILURE);
    }
    memcpy(ordered, samples, n * sizeof(double));
    qsort(ordered, n, sizeof(double), compare_double);

    double sum = 0.0;
    for (size_t i = 0; i < n; i++) {
        sum += samples[i];
    }
    double mean = sum / (double)n;
    double variance = 0.0;
    for (size_t i = 0; i < n; i++) {
        double delta = samples[i] - mean;
        variance += delta * delta;
    }
    double sd = sqrt(variance / (double)n);
    const char *host = getenv("BENCH_HOST");
    if (host == NULL) {
        host = "docker-linux";
    }
    const char *implementation =
        strcmp(scheme, "ecdsa-secp256k1") == 0
            ? "openssl-3.0-c-api"
            : "liboqs-0.14.0-c-api";
    printf(
        "native-c,%s,%s,%zu,%.6f,%.6f,%.6f,%.6f,%s,ok,,%zu,%zu,%zu,%s\n",
        scheme,
        op,
        n,
        mean,
        sd,
        percentile(ordered, n, 0.50),
        percentile(ordered, n, 0.95),
        host,
        verify_ok,
        signature_bytes,
        public_key_bytes,
        implementation
    );
    free(ordered);
}

static void fill_message(uint8_t message[32], size_t index) {
    for (size_t byte = 0; byte < 32; byte++) {
        message[byte] = (uint8_t)((index * 131u + byte * 17u + 42u) & 0xffu);
    }
}

static int ecdsa_keypair(EC_KEY **key) {
    *key = EC_KEY_new_by_curve_name(NID_secp256k1);
    return *key != NULL && EC_KEY_generate_key(*key) == 1;
}

static int ecdsa_raw_sign(
    const EC_KEY *key,
    const uint8_t message[32],
    uint8_t signature[65]
) {
    uint8_t digest[SHA256_DIGEST_LENGTH];
    SHA256(message, 32, digest);
    ECDSA_SIG *signed_value = ECDSA_do_sign(digest, sizeof(digest), key);
    if (signed_value == NULL) {
        return 0;
    }
    const BIGNUM *r = NULL;
    const BIGNUM *s = NULL;
    ECDSA_SIG_get0(signed_value, &r, &s);
    int result = BN_bn2binpad(r, signature, 32) == 32 &&
                 BN_bn2binpad(s, signature + 32, 32) == 32;
    signature[64] = 0;
    ECDSA_SIG_free(signed_value);
    return result;
}

static int ecdsa_raw_verify(
    const EC_KEY *key,
    const uint8_t message[32],
    const uint8_t signature[65]
) {
    uint8_t digest[SHA256_DIGEST_LENGTH];
    SHA256(message, 32, digest);
    ECDSA_SIG *value = ECDSA_SIG_new();
    if (value == NULL) {
        return 0;
    }
    BIGNUM *r = BN_bin2bn(signature, 32, NULL);
    BIGNUM *s = BN_bin2bn(signature + 32, 32, NULL);
    if (r == NULL || s == NULL || ECDSA_SIG_set0(value, r, s) != 1) {
        BN_free(r);
        BN_free(s);
        ECDSA_SIG_free(value);
        return 0;
    }
    int result = ECDSA_do_verify(digest, sizeof(digest), value, key);
    ECDSA_SIG_free(value);
    return result == 1;
}

static size_t ecdsa_public_key_bytes(const EC_KEY *key) {
    const EC_GROUP *group = EC_KEY_get0_group(key);
    const EC_POINT *point = EC_KEY_get0_public_key(key);
    return EC_POINT_point2oct(
        group, point, POINT_CONVERSION_COMPRESSED, NULL, 0, NULL
    );
}

static void measure_ecdsa(size_t n, size_t warmup) {
    size_t total = n + warmup;
    double *samples = calloc(n, sizeof(double));
    if (samples == NULL) {
        fprintf(stderr, "ECDSA sample allocation failed\n");
        exit(EXIT_FAILURE);
    }

    for (size_t index = 0; index < total; index++) {
        EC_KEY *key = NULL;
        double start = now_us();
        int ok = ecdsa_keypair(&key);
        double elapsed = now_us() - start;
        if (!ok) {
            fprintf(stderr, "OpenSSL secp256k1 key generation failed\n");
            exit(EXIT_FAILURE);
        }
        if (index >= warmup) {
            samples[index - warmup] = elapsed;
        }
        EC_KEY_free(key);
    }
    size_t keygen_public_key_bytes = 33;
    print_row(
        "ecdsa-secp256k1", "keygen", samples, n, 0, keygen_public_key_bytes, 0
    );
    EC_KEY *fixture = NULL;
    if (!ecdsa_keypair(&fixture)) {
        fprintf(stderr, "OpenSSL secp256k1 fixture generation failed\n");
        exit(EXIT_FAILURE);
    }
    size_t public_key_bytes = ecdsa_public_key_bytes(fixture);
    uint8_t signature[65];
    uint8_t message[32];

    for (size_t index = 0; index < total; index++) {
        fill_message(message, index);
        double start = now_us();
        if (!ecdsa_raw_sign(fixture, message, signature)) {
            fprintf(stderr, "OpenSSL ECDSA signing failed\n");
            exit(EXIT_FAILURE);
        }
        double elapsed = now_us() - start;
        if (index >= warmup) {
            samples[index - warmup] = elapsed;
        }
    }
    print_row("ecdsa-secp256k1", "sign", samples, n, 65, public_key_bytes, 0);

    size_t verify_ok = 0;
    for (size_t index = 0; index < total; index++) {
        fill_message(message, index);
        if (!ecdsa_raw_sign(fixture, message, signature)) {
            fprintf(stderr, "OpenSSL ECDSA fixture signing failed\n");
            exit(EXIT_FAILURE);
        }
        double start = now_us();
        int valid = ecdsa_raw_verify(fixture, message, signature);
        double elapsed = now_us() - start;
        if (index >= warmup) {
            samples[index - warmup] = elapsed;
            verify_ok += valid ? 1 : 0;
        }
    }
    print_row(
        "ecdsa-secp256k1", "verify", samples, n, 65, public_key_bytes, verify_ok
    );
    EC_KEY_free(fixture);
    free(samples);
}

static void measure_oqs(
    const char *scheme_name,
    const char *oqs_name,
    size_t n,
    size_t warmup
) {
    OQS_SIG *signature_scheme = OQS_SIG_new(oqs_name);
    if (signature_scheme == NULL) {
        fprintf(stderr, "liboqs algorithm unavailable: %s\n", oqs_name);
        exit(EXIT_FAILURE);
    }
    size_t total = n + warmup;
    double *samples = calloc(n, sizeof(double));
    uint8_t *public_key = malloc(signature_scheme->length_public_key);
    uint8_t *secret_key = malloc(signature_scheme->length_secret_key);
    uint8_t *signature = malloc(signature_scheme->length_signature);
    if (samples == NULL || public_key == NULL || secret_key == NULL ||
        signature == NULL) {
        fprintf(stderr, "liboqs allocation failed for %s\n", scheme_name);
        exit(EXIT_FAILURE);
    }

    for (size_t index = 0; index < total; index++) {
        uint8_t *key = malloc(signature_scheme->length_public_key);
        uint8_t *secret = malloc(signature_scheme->length_secret_key);
        if (key == NULL || secret == NULL) {
            fprintf(stderr, "liboqs keygen allocation failed\n");
            exit(EXIT_FAILURE);
        }
        double start = now_us();
        OQS_STATUS status = OQS_SIG_keypair(signature_scheme, key, secret);
        double elapsed = now_us() - start;
        free(key);
        free(secret);
        if (status != OQS_SUCCESS) {
            fprintf(stderr, "liboqs key generation failed for %s\n", scheme_name);
            exit(EXIT_FAILURE);
        }
        if (index >= warmup) {
            samples[index - warmup] = elapsed;
        }
    }
    print_row(
        scheme_name,
        "keygen",
        samples,
        n,
        0,
        signature_scheme->length_public_key,
        0
    );

    if (OQS_SIG_keypair(signature_scheme, public_key, secret_key) != OQS_SUCCESS) {
        fprintf(stderr, "liboqs fixture key generation failed for %s\n", scheme_name);
        exit(EXIT_FAILURE);
    }
    uint8_t message[32];
    size_t signature_length = 0;
    for (size_t index = 0; index < total; index++) {
        fill_message(message, index);
        double start = now_us();
        OQS_STATUS status = OQS_SIG_sign(
            signature_scheme,
            signature,
            &signature_length,
            message,
            sizeof(message),
            secret_key
        );
        double elapsed = now_us() - start;
        if (status != OQS_SUCCESS) {
            fprintf(stderr, "liboqs signing failed for %s\n", scheme_name);
            exit(EXIT_FAILURE);
        }
        if (index >= warmup) {
            samples[index - warmup] = elapsed;
        }
    }
    print_row(
        scheme_name,
        "sign",
        samples,
        n,
        signature_length,
        signature_scheme->length_public_key,
        0
    );

    size_t verify_ok = 0;
    for (size_t index = 0; index < total; index++) {
        fill_message(message, index);
        if (OQS_SIG_sign(
                signature_scheme,
                signature,
                &signature_length,
                message,
                sizeof(message),
                secret_key
            ) != OQS_SUCCESS) {
            fprintf(stderr, "liboqs fixture signing failed for %s\n", scheme_name);
            exit(EXIT_FAILURE);
        }
        double start = now_us();
        OQS_STATUS status = OQS_SIG_verify(
            signature_scheme,
            message,
            sizeof(message),
            signature,
            signature_length,
            public_key
        );
        double elapsed = now_us() - start;
        if (index >= warmup) {
            samples[index - warmup] = elapsed;
            verify_ok += status == OQS_SUCCESS ? 1 : 0;
        }
    }
    print_row(
        scheme_name,
        "verify",
        samples,
        n,
        signature_length,
        signature_scheme->length_public_key,
        verify_ok
    );

    free(public_key);
    free(secret_key);
    free(signature);
    free(samples);
    OQS_SIG_free(signature_scheme);
}

int main(void) {
    size_t n = DEFAULT_N;
    size_t warmup = DEFAULT_WARMUP;
    const char *n_env = getenv("BENCH_N");
    const char *warmup_env = getenv("BENCH_WARMUP");
    if (n_env != NULL) {
        n = (size_t)strtoul(n_env, NULL, 10);
    }
    if (warmup_env != NULL) {
        warmup = (size_t)strtoul(warmup_env, NULL, 10);
    }
    if (n < 1000 || warmup < 50) {
        fprintf(stderr, "BENCH_N must be >=1000 and BENCH_WARMUP >=50\n");
        return EXIT_FAILURE;
    }

    printf(
        "backend,scheme,op,n,mean_us,sd_us,p50_us,p95_us,host,status,error,verify_ok,sig_bytes,pk_bytes,implementation\n"
    );
    measure_ecdsa(n, warmup);
    measure_oqs("ml-dsa-44", "ML-DSA-44", n, warmup);
    measure_oqs("ml-dsa-65", "ML-DSA-65", n, warmup);
    measure_oqs("falcon-512", "Falcon-512", n, warmup);
    return EXIT_SUCCESS;
}
