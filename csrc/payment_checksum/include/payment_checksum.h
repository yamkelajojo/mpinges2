#ifndef PAYMENT_CHECKSUM_H
#define PAYMENT_CHECKSUM_H

#ifdef __cplusplus
extern "C" {
#endif

/* Luhn algorithm validation for card numbers and reference strings.
 * Returns 1 if valid, 0 if invalid. */
int pcs_luhn_validate(const char *number);

/* ISO 8583-style reference validation: basic structural check
 * for M-Pesa / Ozow reference formats (alphanumeric, length bounds).
 * Returns 1 if valid. */
int pcs_iso8583_validate_ref(const char *ref, int min_len, int max_len);

#ifdef __cplusplus
}
#endif

#endif /* PAYMENT_CHECKSUM_H */
