#include "pep_distance.h"

#include <math.h>

/* Earth mean radius in kilometres. */
#define PDR_EARTH_RADIUS_KM 6371.0

/* Pi (kept explicit so no feature-test macro is needed for M_PI). */
#define PDR_PI 3.14159265358979323846

/* Convert degrees to radians. */
static double pdr_to_radians(double deg) {
    return deg * (PDR_PI / 180.0);
}

double pdc_haversine_km(double lat1, double lng1, double lat2, double lng2) {
    double phi1 = pdr_to_radians(lat1);
    double phi2 = pdr_to_radians(lat2);
    double dphi = pdr_to_radians(lat2 - lat1);
    double dlambda = pdr_to_radians(lng2 - lng1);

    double a = sin(dphi / 2.0) * sin(dphi / 2.0)
             + cos(phi1) * cos(phi2) * sin(dlambda / 2.0) * sin(dlambda / 2.0);
    double c = 2.0 * atan2(sqrt(a), sqrt(1.0 - a));

    return PDR_EARTH_RADIUS_KM * c;
}

int pdc_find_nearest_store_index(
    double lat, double lng,
    const double *store_lats, const double *store_lngs, int n
) {
    if (n <= 0 || !store_lats || !store_lngs) return -1;

    int best = -1;
    double best_dist = 0.0;

    for (int i = 0; i < n; i++) {
        double dist = pdc_haversine_km(lat, lng, store_lats[i], store_lngs[i]);
        if (best < 0 || dist < best_dist) {
            best_dist = dist;
            best = i;
        }
    }

    return best;
}

void pdc_batch_distances_km(
    const double *customer_lats, const double *customer_lngs,
    const double *store_lats, const double *store_lngs,
    int n_customers, int n_stores, double *out
) {
    if (!customer_lats || !customer_lngs || !store_lats || !store_lngs || !out)
        return;
    if (n_customers <= 0 || n_stores <= 0) return;

    for (int i = 0; i < n_customers; i++) {
        double clat = customer_lats[i];
        double clng = customer_lngs[i];
        for (int j = 0; j < n_stores; j++) {
            out[i * n_stores + j] = pdc_haversine_km(clat, clng, store_lats[j], store_lngs[j]);
        }
    }
}
