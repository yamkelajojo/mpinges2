package com.mpinge.boutique.data.local

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map

val Context.mpingeDataStore: DataStore<Preferences> by preferencesDataStore(name = "mpinge_prefs")

class DataStoreKeyValueStore(private val context: Context) : KeyValueStore {
    override suspend fun getString(key: String): String? =
        context.mpingeDataStore.data.map { it[stringPreferencesKey(key)] }.first()

    override suspend fun putString(key: String, value: String?) {
        context.mpingeDataStore.edit { prefs ->
            if (value == null) prefs.remove(stringPreferencesKey(key))
            else prefs[stringPreferencesKey(key)] = value
        }
    }

    override suspend fun remove(key: String) {
        putString(key, null)
    }
}
