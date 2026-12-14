package com.mpinge.boutique.data.api.dto

import kotlinx.serialization.Serializable

@Serializable
data class User(
    val id: Int,
    val name: String,
    val email: String,
    val phone: String? = null,
    val role: String,
    val is_active: Boolean = true,
    val created_at: String? = null,
)

@Serializable
data class AuthToken(
    val access_token: String,
    val token_type: String = "bearer",
    val user: User,
)

@Serializable
data class LoginRequest(val email: String, val password: String)

@Serializable
data class RegisterRequest(
    val name: String,
    val email: String,
    val password: String,
    val phone: String? = null,
)
