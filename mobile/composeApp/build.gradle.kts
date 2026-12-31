import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    alias(libs.plugins.kotlinMultiplatform)
    alias(libs.plugins.androidApplication)
    alias(libs.plugins.composeMultiplatform)
    alias(libs.plugins.composeCompiler)
    alias(libs.plugins.kotlinSerialization)
}

kotlin {
    androidTarget {
        compilerOptions {
            jvmTarget.set(JvmTarget.JVM_17)
        }
    }

    listOf(iosX64(), iosArm64(), iosSimulatorArm64()).forEach { target ->
        target.binaries.framework {
            baseName = "ComposeApp"
            isStatic = true
        }
    }

    sourceSets {
        commonMain.dependencies {
            implementation(compose.runtime)
            implementation(compose.foundation)
            implementation(compose.material3)
            implementation(compose.materialIconsExtended)
            implementation(compose.ui)
            implementation(compose.components.resources)
            implementation(compose.components.uiToolingPreview)
            implementation(libs.androidx.lifecycle.viewmodel.compose)
            implementation(libs.androidx.lifecycle.runtime.compose)
            implementation(libs.androidx.navigation.compose)
            implementation(libs.ktor.client.core)
            implementation(libs.ktor.client.content.negotiation)
            implementation(libs.ktor.serialization.kotlinx.json)
            implementation(libs.ktor.client.websockets)
            implementation(libs.kotlinx.coroutines.core)
            implementation(libs.kotlinx.serialization.json)
            implementation(libs.koin.core)
            implementation(libs.koin.compose)
            implementation(libs.koin.compose.viewmodel)
            implementation(libs.coil.compose)
            implementation(libs.coil.network.ktor3)
        }
        commonTest.dependencies {
            implementation(kotlin("test"))
            implementation(libs.kotlinx.coroutines.test)
            implementation(libs.ktor.client.mock)
            implementation(libs.koin.test)
        }
        androidMain.dependencies {
            implementation(compose.preview)
            implementation(libs.androidx.activity.compose)
            implementation(libs.ktor.client.okhttp)
            implementation(libs.koin.android)
            implementation(libs.androidx.datastore.preferences)
            implementation(libs.maplibre.android.sdk)
        }
        iosMain.dependencies {
            implementation(libs.ktor.client.darwin)
        }
        androidInstrumentedTest.dependencies {
            implementation(libs.androidx.test.junit)
            implementation(libs.androidx.test.runner)
            implementation(libs.kotlinx.coroutines.test)
            implementation(libs.androidx.compose.ui.test.junit4)
            implementation(libs.ktor.client.mock)
        }
    }
}

android {
    namespace = "com.mpinge.boutique"
    compileSdk = 36

    defaultConfig {
        applicationId = "com.mpinge.boutique"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    buildFeatures {
        buildConfig = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    // The release API base URL comes from the build, not from a placeholder
    // committed here: -PMPINGE_API_BASE_URL=https://api.example.com/api/v1 or
    // MPINGE_API_BASE_URL in gradle.properties. It fails the build when unset
    // rather than silently pointing a release at the example host.
    val releaseApiBaseUrl: String = (project.findProperty("MPINGE_API_BASE_URL") as String?)
        ?: System.getenv("MPINGE_API_BASE_URL")
        ?: ""

    // Release signing, also from the build. Credentials live in the keystore
    // referenced here; nothing secret is committed to the repository.
    val keystorePath: String = (project.findProperty("MPINGE_KEYSTORE") as String?)
        ?: System.getenv("MPINGE_KEYSTORE")
        ?: ""
    val keystorePassword: String = (project.findProperty("MPINGE_KEYSTORE_PASSWORD") as String?)
        ?: System.getenv("MPINGE_KEYSTORE_PASSWORD")
        ?: ""
    val keyAlias: String = (project.findProperty("MPINGE_KEY_ALIAS") as String?)
        ?: System.getenv("MPINGE_KEY_ALIAS")
        ?: ""
    val keyPassword: String = (project.findProperty("MPINGE_KEY_PASSWORD") as String?)
        ?: System.getenv("MPINGE_KEY_PASSWORD")
        ?: ""

    signingConfigs {
        if (keystorePath.isNotBlank()) {
            create("release") {
                storeFile = file(keystorePath)
                storePassword = keystorePassword
                this.keyAlias = keyAlias
                keyPassword = keyPassword
            }
        }
    }

    buildTypes {
        debug {
            buildConfigField("String", "API_BASE_URL", "\"http://10.0.2.2:8000/api/v1\"")
        }
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
            signingConfigs.findByName("release")?.let { signingConfig = it }
            if (releaseApiBaseUrl.isBlank()) {
                throw GradleException(
                    "MPINGE_API_BASE_URL must be set to build a release. Pass " +
                        "-PMPINGE_API_BASE_URL=https://your.api/api/v1 or set the " +
                        "MPINGE_API_BASE_URL environment variable."
                )
            }
            buildConfigField("String", "API_BASE_URL", "\"${releaseApiBaseUrl}\"")
        }
    }

    packaging {
        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
        }
    }
}

dependencies {
    debugImplementation(compose.uiTooling)
    debugImplementation("androidx.compose.ui:ui-test-manifest:1.8.2")
}

compose.resources {
    publicResClass = true
    packageOfResClass = "com.mpinge.boutique.resources"
}
