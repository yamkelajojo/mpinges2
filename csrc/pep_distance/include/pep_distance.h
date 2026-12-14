#ifndef PEP_DISTANCE_H
#define PEP_DISTANCE_H

#ifdef __cplusplus
extern "C" {
#endif

/* Great-circle (haversine) distance between two points in kilometres.
 * Earth mean radius of 6371 km is used. */
double pdc_haversine_km(double lat1, double lng1, double lat2, double lng2);

/* Return the index of the store nearest to (lat, lng).
 * Returns -1 if n <= 0 or either store array is NULL. */
int pdc_find_nearest_store_index(
    double lat, double lng,
    const double *store_lats, const double *store_lngs, int n
);

/* Batch haversine distances in kilometres.
 * out[i * n_stores + j] = distance from customer i to store j.
 * out must point to n_customers * n_stores doubles. */
void pdc_batch_distances_km(
    const double *customer_lats, const double *customer_lngs,
    const double *store_lats, const double *store_lngs,
    int n_customers, int n_stores, double *out
);

#ifdef __cplusplus
}
#endif

#endif /* PEP_DISTANCE_H */
