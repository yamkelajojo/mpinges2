#include "payment_checksum.h"
#include <ctype.h>
#include <string.h>

int pcs_luhn_validate(const char *number) {
    if (!number) return 0;

    int len = (int)strlen(number);
    if (len < 2) return 0;

    int sum = 0;
    int alternate = 0;

    /* Process from right to left */
    for (int i = len - 1; i >= 0; i--) {
        char c = number[i];
        if (!isdigit((unsigned char)c)) {
            /* Allow spaces/dashes to be skipped */
            if (c == ' ' || c == '-' || c == '\t') continue;
            return 0;
        }

        int digit = c - '0';

        if (alternate) {
            digit *= 2;
            if (digit > 9) digit -= 9;
        }

        sum += digit;
        alternate = !alternate;
    }

    return (sum % 10 == 0) ? 1 : 0;
}

int pcs_iso8583_validate_ref(const char *ref, int min_len, int max_len) {
    if (!ref) return 0;

    int len = 0;
    int alnum = 0;

    for (const char *p = ref; *p; p++) {
        char c = *p;
        if (isalnum((unsigned char)c)) {
            alnum++;
            len++;
        } else if (c == '-' || c == '_' || c == ' ') {
            /* separators allowed but not counted as alnum */
            len++;
        } else {
            return 0;
        }
    }

    if (len < min_len || len > max_len) return 0;
    if (alnum < 1) return 0; /* must contain at least one alphanumeric */

    return 1;
}
