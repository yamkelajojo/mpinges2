package com.mpinge.boutique.data.api

class ApiError(val status: Int, message: String) : Exception(message)
