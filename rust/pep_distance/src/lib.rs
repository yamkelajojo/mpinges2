//! Rust distance calculation module for PEP PAXI store locator.
//!
//! Provides haversine great-circle distance and nearest-store search.
//! Compile as a C-compatible shared library (`cdylib`) so Python can call
//! it via `ctypes` for performance-critical distance lookups.

use std::f64::consts::PI;

/// Earth's mean radius in kilometres.
const EARTH_RADIUS_KM: f64 = 6371.0;

/// Convert degrees to radians.
#[inline]
fn to_radians(deg: f64) -> f64 {
    deg * PI / 180.0
}

/// Haversine great-circle distance between two points in kilometres.
///
/// # Arguments
/// * `lat1` - Latitude of point 1 (degrees)
/// * `lng1` - Longitude of point 1 (degrees)
/// * `lat2` - Latitude of point 2 (degrees)
/// * `lng2` - Longitude of point 2 (degrees)
///
/// # Returns
/// Distance in kilometres.
#[no_mangle]
pub extern "C" fn haversine_km(lat1: f64, lng1: f64, lat2: f64, lng2: f64) -> f64 {
    let lat1 = to_radians(lat1);
    let lng1 = to_radians(lng1);
    let lat2 = to_radians(lat2);
    let lng2 = to_radians(lng2);

    let dlat = lat2 - lat1;
    let dlng = lng2 - lng1;

    let a = (dlat / 2.0).sin().powi(2)
        + lat1.cos() * lat2.cos() * (dlng / 2.0).sin().powi(2);
    let c = 2.0 * a.sqrt().asin();

    EARTH_RADIUS_KM * c
}

/// Find the nearest PEP PAXI store to a given location.
///
/// # Arguments
/// * `user_lat` - User latitude (degrees)
/// * `user_lng` - User longitude (degrees)
/// * `stores` - Pointer to array of store coordinates (lat, lng pairs)
/// * `store_count` - Number of stores
/// * `out_index` - Output index of nearest store
/// * `out_distance` - Output distance to nearest store (km)
#[no_mangle]
pub extern "C" fn find_nearest_store_index(
    user_lat: f64,
    user_lng: f64,
    stores: *const f64,
    store_count: i32,
    out_index: *mut i32,
    out_distance: *mut f64,
) {
    if stores.is_null() || out_index.is_null() || out_distance.is_null() || store_count <= 0 {
        return;
    }

    let stores_slice = unsafe { std::slice::from_raw_parts(stores, store_count as usize * 2) };

    let mut best_index: i32 = -1;
    let mut best_distance: f64 = f64::INFINITY;

    for i in 0..store_count as usize {
        let lat = stores_slice[i * 2];
        let lng = stores_slice[i * 2 + 1];
        let dist = haversine_km(user_lat, user_lng, lat, lng);
        if dist < best_distance {
            best_distance = dist;
            best_index = i as i32;
        }
    }

    unsafe {
        *out_index = best_index;
        *out_distance = best_distance;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_same_point_distance_is_zero() {
        let dist = haversine_km(-30.4167, 30.6667, -30.4167, 30.6667);
        assert!((dist - 0.0).abs() < 0.001);
    }

    #[test]
    fn test_known_distance() {
        // Mthwalume to Durban is roughly 75 km
        let dist = haversine_km(-30.4167, 30.6667, -29.8587, 31.0218);
        assert!(dist > 70.0 && dist < 85.0);
    }

    #[test]
    fn test_find_nearest_returns_self() {
        let stores: [f64; 6] = [
            -30.4167, 30.6667, // Mthwalume
            -26.1512, 28.0413, // Johannesburg
            -33.9249, 18.4241, // Cape Town
        ];
        let mut index: i32 = -1;
        let mut distance: f64 = 0.0;

        unsafe {
            find_nearest_store_index(
                -30.4167,
                30.6667,
                stores.as_ptr(),
                3,
                &mut index,
                &mut distance,
            );
        }

        assert_eq!(index, 0);
        assert!((distance - 0.0).abs() < 0.001);
    }
}
