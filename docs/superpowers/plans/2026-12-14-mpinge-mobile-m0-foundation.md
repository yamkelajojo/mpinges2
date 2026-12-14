# Mpinge Mobile M0 (Foundation) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stand up the `mobile/` Kotlin Multiplatform project so the app launches on Android with the Mpinge design system, a 4-tab navigation shell, local storage, a Ktor API client, and Koin DI wired end-to-end.

**Architecture:** Single `:composeApp` module (Compose Multiplatform shared UI). `commonMain` holds UI, design system, API client, and stores behind interfaces; `androidMain` provides Android actuals (BuildConfig URL, DataStore, Keystore, OkHttp engine); `iosMain` holds compile-ready stubs. MVVM via ViewModel + StateFlow, Koin for DI.

**Tech Stack:** Kotlin 2.1.21, Compose Multiplatform 1.8.1, AGP 8.9.2, Gradle 8.13, Ktor 3.1.2, kotlinx.serialization, Koin 4.0.4, androidx Navigation Compose (KMP), DataStore Preferences, Coil 3, JDK 21, Android SDK 36.

**Spec:** `docs/superpowers/specs/2026-12-14-mpinge-mobile-v1-design.md`

## Global Constraints

- App name `Mpinge`; applicationId/namespace `com.mpinge.boutique`.
- minSdk 26, compileSdk 36, targetSdk 36; phone-first portrait; light theme only.
- Module lives at `mobile/`, single module `:composeApp`; iOS targets declared but never built on Windows (`kotlin.native.ignoreDisabledTargets=true`).
- Design tokens must equal `frontend/src/theme.css` exactly (rose `#8F2D56`, canvas `#FAF7F4`, ink `#1E1419`, etc.); no font weight above 400.
- Debug API base URL `http://10.0.2.2:8000/api/v1`; cleartext HTTP only for `10.0.2.2`/`localhost` via network security config; release URL is an HTTPS placeholder.
- Auth token stored only via `SecureTokenStore` (Android Keystore AES-GCM). Cart session and wishlist use plain `KeyValueStore`.
- Versions are pinned in `gradle/libs.versions.toml`. If a coordinate fails to resolve, bump to the nearest published patch and record the bump in the commit message.
- Repo is not a git repository yet: Task 1 initializes git at the repo root if absent. Commit after every task.
- Backend for manual verification: `.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000` from the repo root.

## Review Focus

- Emulator reaching the host backend at `10.0.2.2:8000` while cleartext is blocked elsewhere.
- Font resources failing to render (missing/invalid TTF, wrong resource casing) silently falling back to default type.
- Keystore encrypt/decrypt round-trip across app restarts (IV handling, key alias reuse).
- Cart session header: value returned by the backend on first add must be persisted and re-sent.
- iOS source set stubs drifting from the `commonMain` interfaces (they must compile on macOS later).

---

### Task 1: Gradle KMP scaffold

**Files:**
- Create: `mobile/settings.gradle.kts`, `mobile/build.gradle.kts`, `mobile/gradle.properties`, `mobile/gradle/libs.versions.toml`
- Create: `mobile/composeApp/build.gradle.kts`
- Create: `mobile/composeApp/src/androidMain/AndroidManifest.xml`
- Create: `mobile/composeApp/src/androidMain/res/xml/network_security_config.xml`
- Create: `mobile/composeApp/src/androidMain/kotlin/com/mpinge/boutique/MainActivity.kt`
- Create: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/App.kt`

**Interfaces:**
- Produces: Gradle project `:composeApp`; `App()` composable entry point; `MainActivity` component `com.mpinge.boutique/.MainActivity`.

- [ ] **Step 1: Initialize git (if absent) at the repo root**

Run: `git init` (only if `git rev-parse --is-inside-work-tree` fails). Then `git add -A; git commit -m "chore: baseline before mobile app"`.

- [ ] **Step 2: Generate the Gradle wrapper**

Gradle is not installed on the machine. Run:

```powershell
New-Item -ItemType Directory -Force mobile | Out-Null
Invoke-WebRequest https://services.gradle.org/distributions/gradle-8.13-bin.zip -OutFile $env:TEMP\gradle-8.13-bin.zip
Expand-Archive $env:TEMP\gradle-8.13-bin.zip -DestinationPath $env:TEMP
& "$env:TEMP\gradle-8.13\bin\gradle.bat" wrapper --gradle-version 8.13 --project-dir mobile
```
Expected: `mobile/gradlew.bat`, `mobile/gradle/wrapper/gradle-wrapper.jar`.

- [ ] **Step 3: Write the Gradle configuration files**

`mobile/settings.gradle.kts`:

```kotlin
pluginManagement {
    repositories {
        google { content { includeGroupByRegex("com\\.android.*"); includeGroupByRegex("com\\.google.*"); includeGroupByRegex("androidx.*") } }
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositories { google(); mavenCentral() }
}
rootProject.name = "MpingeMobile"
include(":composeApp")
```

`mobile/gradle.properties`:

```properties
org.gradle.jvmargs=-Xmx4g -Dfile.encoding=UTF-8
kotlin.code.style=official
kotlin.native.ignoreDisabledTargets=true
android.useAndroidX=true
android.nonTransitiveRClass=true
```

`mobile/gradle/libs.versions.toml` (versions per the header; add libraries as tasks need them):

```toml
[versions]
agp = "8.9.2"
kotlin = "2.1.21"
composeMultiplatform = "1.8.1"
androidx-activityCompose = "1.10.1"
androidx-lifecycle = "2.9.0"
androidx-navigation = "2.9.0"
ktor = "3.1.2"
kotlinx-coroutines = "1.10.1"
kotlinx-serialization = "1.8.0"
koin = "4.0.4"
coil = "3.1.0"
androidx-datastore = "1.1.4"
androidx-test-junit = "1.2.1"
androidx-test-runner = "1.6.2"

[libraries]
androidx-activity-compose = { module = "androidx.activity:activity-compose", version.ref = "androidx-activityCompose" }
androidx-lifecycle-viewmodel-compose = { module = "org.jetbrains.androidx.lifecycle:lifecycle-viewmodel-compose", version.ref = "androidx-lifecycle" }
androidx-lifecycle-runtime-compose = { module = "org.jetbrains.androidx.lifecycle:lifecycle-runtime-compose", version.ref = "androidx-lifecycle" }
androidx-navigation-compose = { module = "org.jetbrains.androidx.navigation:navigation-compose", version.ref = "androidx-navigation" }
ktor-client-core = { module = "io.ktor:ktor-client-core", version.ref = "ktor" }
ktor-client-okhttp = { module = "io.ktor:ktor-client-okhttp", version.ref = "ktor" }
ktor-client-content-negotiation = { module = "io.ktor:ktor-client-content-negotiation", version.ref = "ktor" }
ktor-serialization-kotlinx-json = { module = "io.ktor:ktor-serialization-kotlinx-json", version.ref = "ktor" }
ktor-client-websockets = { module = "io.ktor:ktor-client-websockets", version.ref = "ktor" }
ktor-client-logging = { module = "io.ktor:ktor-client-logging", version.ref = "ktor" }
ktor-client-mock = { module = "io.ktor:ktor-client-mock", version.ref = "ktor" }
kotlinx-coroutines-core = { module = "org.jetbrains.kotlinx:kotlinx-coroutines-core", version.ref = "kotlinx-coroutines" }
kotlinx-coroutines-test = { module = "org.jetbrains.kotlinx:kotlinx-coroutines-test", version.ref = "kotlinx-coroutines" }
kotlinx-serialization-json = { module = "org.jetbrains.kotlinx:kotlinx-serialization-json", version.ref = "kotlinx-serialization" }
koin-core = { module = "io.insert-koin:koin-core", version.ref = "koin" }
koin-android = { module = "io.insert-koin:koin-android", version.ref = "koin" }
koin-compose = { module = "io.insert-koin:koin-compose", version.ref = "koin" }
koin-compose-viewmodel = { module = "io.insert-koin:koin-compose-viewmodel", version.ref = "koin" }
koin-test = { module = "io.insert-koin:koin-test", version.ref = "koin" }
coil-compose = { module = "io.coil-kt.coil3:coil-compose", version.ref = "coil" }
coil-network-ktor3 = { module = "io.coil-kt.coil3:coil-network-ktor3", version.ref = "coil" }
androidx-datastore-preferences = { module = "androidx.datastore:datastore-preferences", version.ref = "androidx-datastore" }
androidx-test-junit = { module = "androidx.test.ext:junit", version.ref = "androidx-test-junit" }
androidx-test-runner = { module = "androidx.test:runner", version.ref = "androidx-test-runner" }

[plugins]
androidApplication = { id = "com.android.application", version.ref = "agp" }
composeMultiplatform = { id = "org.jetbrains.compose", version.ref = "composeMultiplatform" }
composeCompiler = { id = "org.jetbrains.kotlin.plugin.compose", version.ref = "kotlin" }
kotlinMultiplatform = { id = "org.jetbrains.kotlin.multiplatform", version.ref = "kotlin" }
kotlinSerialization = { id = "org.jetbrains.kotlin.plugin.serialization", version.ref = "kotlin" }
```

`mobile/build.gradle.kts`:

```kotlin
plugins {
    alias(libs.plugins.androidApplication) apply false
    alias(libs.plugins.composeMultiplatform) apply false
    alias(libs.plugins.composeCompiler) apply false
    alias(libs.plugins.kotlinMultiplatform) apply false
    alias(libs.plugins.kotlinSerialization) apply false
}
```

- [ ] **Step 4: Write `mobile/composeApp/build.gradle.kts`**

```kotlin
import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    alias(libs.plugins.kotlinMultiplatform)
    alias(libs.plugins.androidApplication)
    alias(libs.plugins.composeMultiplatform)
    alias(libs.plugins.composeCompiler)
    alias(libs.plugins.kotlinSerialization)
}

kotlin {
    androidTarget { compilerOptions { jvmTarget.set(JvmTarget.JVM_17) } }
    listOf(iosX64(), iosArm64(), iosSimulatorArm64()).forEach { target ->
        target.binaries.framework { baseName = "ComposeApp"; isStatic = true }
    }
    sourceSets {
        commonMain.dependencies {
            implementation(compose.runtime)
            implementation(compose.foundation)
            implementation(compose.material3)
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
        }
        androidInstrumentedTest.dependencies {
            implementation(libs.androidx.test.junit)
            implementation(libs.androidx.test.runner)
            implementation(libs.kotlinx.coroutines.test)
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
    buildFeatures { buildConfig = true }
    buildTypes {
        debug { buildConfigField("String", "API_BASE_URL", "\"http://10.0.2.2:8000/api/v1\"") }
        release { buildConfigField("String", "API_BASE_URL", "\"https://api.mpinge.example/api/v1\"") }
    }
    packaging { resources { excludes += "/META-INF/{AL2.0,LGPL2.1}" } }
}

dependencies { debugImplementation(compose.uiTooling) }

compose.resources {
    publicResClass = true
    packageOfResClass = "com.mpinge.boutique.resources"
}
```

- [ ] **Step 5: Write the Android manifest, network config, MainActivity, and placeholder App()**

`AndroidManifest.xml`:

```xml
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.INTERNET" />
    <application
        android:label="Mpinge"
        android:networkSecurityConfig="@xml/network_security_config"
        android:supportsRtl="true"
        android:theme="@android:style/Theme.Material.Light.NoActionBar">
        <activity android:name=".MainActivity" android:exported="true"
            android:configChanges="orientation|screenSize|screenLayout|keyboardHidden|mnc|colorMode|density|fontScale|fontWeightAdjustment|keyboard|layoutDirection|locale|mcc|navigation|smallestScreenSize|touchscreen|uiMode">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
```

`res/xml/network_security_config.xml`:

```xml
<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
    <base-config cleartextTrafficPermitted="false" />
    <domain-config cleartextTrafficPermitted="true">
        <domain includeSubdomains="false">10.0.2.2</domain>
        <domain includeSubdomains="false">localhost</domain>
    </domain-config>
</network-security-config>
```

`MainActivity.kt`:

```kotlin
package com.mpinge.boutique

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        setContent { App() }
    }
}
```

`App.kt` placeholder:

```kotlin
package com.mpinge.boutique

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable

@Composable
fun App() {
    MaterialTheme { Text("Mpinge") }
}
```

- [ ] **Step 6: Build the debug APK**

Run: `cd mobile; .\gradlew.bat :composeApp:assembleDebug`
Expected: `BUILD SUCCESSFUL`, APK at `mobile/composeApp/build/outputs/apk/debug/composeApp-debug.apk`.

- [ ] **Step 7: Run on the emulator**

Start the emulator in the background (it is the only AVD): `& "$env:ANDROID_HOME\emulator\emulator.exe" -avd Pixel_3a_API_34 -no-snapshot-load -no-boot-anim`, wait with `"$env:ANDROID_HOME\platform-tools\adb.exe" wait-for-device`, then:

```powershell
.\gradlew.bat :composeApp:installDebug
& "$env:ANDROID_HOME\platform-tools\adb.exe" shell am start -n com.mpinge.boutique/.MainActivity
```
Expected: app opens showing "Mpinge" on the emulator.

- [ ] **Step 8: Commit**

```bash
git add mobile
git commit -m "feat(mobile): scaffold KMP Compose Multiplatform project"
```

---

### Task 2: Design system (tokens, fonts, theme)

**Files:**
- Create: `mobile/composeApp/src/commonMain/composeResources/font/josefin_sans_300.ttf`, `josefin_sans_400.ttf`, `cormorant_garamond_300.ttf`, `cormorant_garamond_400.ttf`, `cormorant_garamond_300_italic.ttf`, `cormorant_garamond_400_italic.ttf`
- Create: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/design/Color.kt`, `Type.kt`, `Motion.kt`, `Dimens.kt`, `Theme.kt`
- Create: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/ui/DesignGallery.kt`
- Test: `mobile/composeApp/src/commonTest/kotlin/com/mpinge/boutique/design/ColorTokensTest.kt`

**Interfaces:**
- Produces: `object MpingeColors` (UPPER_CASE Color vals: `Canvas, Stone, StoneDeep, Blush, BlushSoft, Surface, Ink, InkSoft, InkMuted, Rose, RoseHover, RoseDust, RoseVivid, Velvet, VelvetSoft, Border, BorderStrong, Gold`), `val MpingeTypography: Typography`, `object MpingeMotion`, `object MpingeDimens`, `@Composable fun MpingeTheme(content: @Composable () -> Unit)`.

- [ ] **Step 1: Download the fonts (exact URLs verified 2026-12-14)**

```powershell
$dir = "mobile/composeApp/src/commonMain/composeResources/font"
New-Item -ItemType Directory -Force $dir | Out-Null
curl.exe -L -o "$dir/josefin_sans_300.ttf" "https://fonts.gstatic.com/s/josefinsans/v34/Qw3PZQNVED7rKGKxtqIqX5E-AVSJrOCfjY46_GbQXME.ttf"
curl.exe -L -o "$dir/josefin_sans_400.ttf" "https://fonts.gstatic.com/s/josefinsans/v34/Qw3PZQNVED7rKGKxtqIqX5E-AVSJrOCfjY46_DjQXME.ttf"
curl.exe -L -o "$dir/cormorant_garamond_300.ttf" "https://fonts.gstatic.com/s/cormorantgaramond/v21/co3umX5slCNuHLi8bLeY9MK7whWMhyjypVO7abI26QOD_qE6GnM.ttf"
curl.exe -L -o "$dir/cormorant_garamond_400.ttf" "https://fonts.gstatic.com/s/cormorantgaramond/v21/co3umX5slCNuHLi8bLeY9MK7whWMhyjypVO7abI26QOD_v86GnM.ttf"
curl.exe -L -o "$dir/cormorant_garamond_300_italic.ttf" "https://fonts.gstatic.com/s/cormorantgaramond/v21/co3smX5slCNuHLi8bLeY9MK7whWMhyjYrGFEsdtdc62E6zd5rDDOjw.ttf"
curl.exe -L -o "$dir/cormorant_garamond_400_italic.ttf" "https://fonts.gstatic.com/s/cormorantgaramond/v21/co3smX5slCNuHLi8bLeY9MK7whWMhyjYrGFEsdtdc62E6zd58jDOjw.ttf"
```
Expected: six TTF files, each > 50 KB.

- [ ] **Step 2: Write the failing token test**

`ColorTokensTest.kt`:

```kotlin
package com.mpinge.boutique.design

import androidx.compose.ui.graphics.Color
import kotlin.test.Test
import kotlin.test.assertEquals

class ColorTokensTest {
    @Test fun brand_rose_matches_web_theme() = assertEquals(Color(0xFF8F2D56), MpingeColors.Rose)
    @Test fun canvas_matches_web_theme() = assertEquals(Color(0xFFFAF7F4), MpingeColors.Canvas)
    @Test fun ink_matches_web_theme() = assertEquals(Color(0xFF1E1419), MpingeColors.Ink)
    @Test fun violet_accent_matches_web_theme() = assertEquals(Color(0xFFDA1884), MpingeColors.RoseVivid)
}
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `cd mobile; .\gradlew.bat :composeApp:testDebugUnitTest --tests "com.mpinge.boutique.design.ColorTokensTest"`
Expected: FAIL (unresolved reference `MpingeColors`).

- [ ] **Step 4: Implement `Color.kt`, `Motion.kt`, `Dimens.kt`**

`Color.kt`:

```kotlin
package com.mpinge.boutique.design

import androidx.compose.ui.graphics.Color

object MpingeColors {
    val Canvas = Color(0xFFFAF7F4)
    val Stone = Color(0xFFF2ECE6)
    val StoneDeep = Color(0xFFE7DDD4)
    val Blush = Color(0xFFF3E6EC)
    val BlushSoft = Color(0xFFF8F0F3)
    val Surface = Color(0xFFFFFFFF)
    val Ink = Color(0xFF1E1419)
    val InkSoft = Color(0xFF4E3D45)
    val InkMuted = Color(0xFF7D6A73)
    val Rose = Color(0xFF8F2D56)
    val RoseHover = Color(0xFF742245)
    val RoseDust = Color(0xFFB87E84)
    val RoseVivid = Color(0xFFDA1884)
    val Velvet = Color(0xFF24151D)
    val VelvetSoft = Color(0xFF311D28)
    val Border = Color(0xFFE5D9DF)
    val BorderStrong = Color(0xFFD2C0C9)
    val Gold = Color(0xFFC4A46B)
}
```

`Motion.kt`:

```kotlin
package com.mpinge.boutique.design

import androidx.compose.animation.core.CubicBezierEasing

object MpingeMotion {
    val Ease = CubicBezierEasing(0.22f, 1f, 0.36f, 1f)
    const val DurFast = 180
    const val DurBase = 320
    const val DurSlow = 450
    const val DurReveal = 560
    const val Stagger = 45
    const val DurZoom = 900
}
```

`Dimens.kt`:

```kotlin
package com.mpinge.boutique.design

import androidx.compose.ui.unit.dp

object MpingeDimens {
    val Gutter = 20.dp
    val Section = 48.dp
    val CardRadius = 4.dp
    val ButtonRadius = 4.dp
    val Hairline = 1.dp
}
```

- [ ] **Step 5: Implement `Type.kt` and `Theme.kt`**

`Type.kt` uses Compose Resources fonts:

```kotlin
package com.mpinge.boutique.design

import androidx.compose.material3.Typography
import androidx.compose.runtime.Composable
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import com.mpinge.boutique.resources.Res
import com.mpinge.boutique.resources.cormorant_garamond_300
import com.mpinge.boutique.resources.cormorant_garamond_300_italic
import com.mpinge.boutique.resources.cormorant_garamond_400
import com.mpinge.boutique.resources.cormorant_garamond_400_italic
import com.mpinge.boutique.resources.josefin_sans_300
import com.mpinge.boutique.resources.josefin_sans_400

@Composable
fun mpingeTypography(): Typography {
    val sans = FontFamily(
        Font(Res.font.josefin_sans_300, FontWeight.Light),
        Font(Res.font.josefin_sans_400, FontWeight.Normal),
    )
    val serif = FontFamily(
        Font(Res.font.cormorant_garamond_300, FontWeight.Light),
        Font(Res.font.cormorant_garamond_400, FontWeight.Normal),
        Font(Res.font.cormorant_garamond_300_italic, FontWeight.Light, style = androidx.compose.ui.text.font.FontStyle.Italic),
        Font(Res.font.cormorant_garamond_400_italic, FontWeight.Normal, style = androidx.compose.ui.text.font.FontStyle.Italic),
    )
    return Typography(
        displayLarge = TextStyle(fontFamily = serif, fontWeight = FontWeight.Light, fontSize = 44.sp, lineHeight = 48.sp),
        displayMedium = TextStyle(fontFamily = serif, fontWeight = FontWeight.Light, fontSize = 36.sp, lineHeight = 40.sp),
        headlineLarge = TextStyle(fontFamily = serif, fontWeight = FontWeight.Normal, fontSize = 30.sp, lineHeight = 34.sp),
        headlineMedium = TextStyle(fontFamily = serif, fontWeight = FontWeight.Normal, fontSize = 24.sp, lineHeight = 28.sp),
        titleLarge = TextStyle(fontFamily = sans, fontWeight = FontWeight.Normal, fontSize = 18.sp, letterSpacing = 0.5.sp),
        titleMedium = TextStyle(fontFamily = sans, fontWeight = FontWeight.Normal, fontSize = 15.sp, letterSpacing = 0.4.sp),
        bodyLarge = TextStyle(fontFamily = sans, fontWeight = FontWeight.Light, fontSize = 15.sp, lineHeight = 24.sp),
        bodyMedium = TextStyle(fontFamily = sans, fontWeight = FontWeight.Light, fontSize = 14.sp, lineHeight = 22.sp),
        labelLarge = TextStyle(fontFamily = sans, fontWeight = FontWeight.Normal, fontSize = 13.sp, letterSpacing = 1.sp),
        labelSmall = TextStyle(fontFamily = sans, fontWeight = FontWeight.Normal, fontSize = 11.sp, letterSpacing = 1.2.sp),
    )
}
```

`Theme.kt`:

```kotlin
package com.mpinge.boutique.design

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

@Composable
fun MpingeTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = lightColorScheme(
            primary = MpingeColors.Rose,
            onPrimary = Color.White,
            secondary = MpingeColors.RoseVivid,
            background = MpingeColors.Canvas,
            onBackground = MpingeColors.Ink,
            surface = MpingeColors.Surface,
            onSurface = MpingeColors.Ink,
            surfaceVariant = MpingeColors.Stone,
            onSurfaceVariant = MpingeColors.InkSoft,
            outline = MpingeColors.Border,
            error = MpingeColors.RoseHover,
        ),
        typography = mpingeTypography(),
        content = content,
    )
}
```

- [ ] **Step 6: Build `DesignGallery.kt` and point `App()` at it**

`DesignGallery` renders: a title in Cormorant, all color swatches with hex labels in Josefin, and typography samples for display/headline/body/label. Then change `App.kt` to `MpingeTheme { DesignGallery() }`. This screen is temporary and removed in Task 7.

- [ ] **Step 7: Run the tests and the app**

Run: `cd mobile; .\gradlew.bat :composeApp:testDebugUnitTest --tests "com.mpinge.boutique.design.ColorTokensTest"`
Expected: PASS.

Then `.\gradlew.bat :composeApp:installDebug`, relaunch, and capture a screenshot:
`& "$env:ANDROID_HOME\platform-tools\adb.exe" exec-out screencap -p > mobile/screenshots/m0-theme.png`
Expected: swatches in the exact brand colors and Josefin/Cormorant text rendering (not Roboto/default).

- [ ] **Step 8: Commit**

```bash
git add mobile
git commit -m "feat(mobile): Mpinge design system with bundled fonts"
```

---

### Task 3: Local storage (KeyValueStore, SecureTokenStore, WishlistStore)

**Files:**
- Create: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/data/local/KeyValueStore.kt`, `SecureTokenStore.kt`, `WishlistStore.kt`
- Create: `mobile/composeApp/src/androidMain/kotlin/com/mpinge/boutique/data/local/DataStoreKeyValueStore.kt`, `KeystoreSecureTokenStore.kt`
- Create: `mobile/composeApp/src/iosMain/kotlin/com/mpinge/boutique/data/local/KeyValueStore.ios.kt`, `SecureTokenStore.ios.kt`
- Create: `mobile/composeApp/src/androidInstrumentedTest/kotlin/com/mpinge/boutique/data/local/KeystoreSecureTokenStoreTest.kt`
- Test: `mobile/composeApp/src/commonTest/kotlin/com/mpinge/boutique/data/local/WishlistStoreTest.kt`

**Interfaces:**
- Produces:
  - `interface KeyValueStore { suspend fun getString(key: String): String?; suspend fun putString(key: String, value: String?); suspend fun remove(key: String) }`
  - `interface SecureTokenStore { suspend fun getToken(): String?; suspend fun setToken(token: String?) }`
  - `class WishlistStore(kv: KeyValueStore) { val slugs: StateFlow<Set<String>>; suspend fun toggle(slug: String); suspend fun load(); fun isWishlisted(slug: String): Boolean }`
  - Android actuals `DataStoreKeyValueStore(context: Context)` and `KeystoreSecureTokenStore(kv: KeyValueStore)`.

- [ ] **Step 1: Write the failing wishlist test**

`WishlistStoreTest.kt` (uses an in-memory fake defined in commonTest):

```kotlin
package com.mpinge.boutique.data.local

import kotlinx.coroutines.test.runTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class InMemoryKeyValueStore : KeyValueStore {
    private val map = mutableMapOf<String, String>()
    override suspend fun getString(key: String): String? = map[key]
    override suspend fun putString(key: String, value: String?) { if (value == null) map.remove(key) else map[key] = value }
    override suspend fun remove(key: String) { map.remove(key) }
}

class WishlistStoreTest {
    @Test fun toggle_adds_and_removes_slug_and_persists() = runTest {
        val kv = InMemoryKeyValueStore()
        val store = WishlistStore(kv)
        store.load()
        store.toggle("silk-dress")
        assertTrue(store.isWishlisted("silk-dress"))
        assertEquals(setOf("silk-dress"), store.slugs.value)
        val reloaded = WishlistStore(kv)
        reloaded.load()
        assertEquals(setOf("silk-dress"), reloaded.slugs.value)
        reloaded.toggle("silk-dress")
        assertFalse(reloaded.isWishlisted("silk-dress"))
    }
}
```

- [ ] **Step 2: Run it to verify it fails**

Run: `cd mobile; .\gradlew.bat :composeApp:testDebugUnitTest --tests "com.mpinge.boutique.data.local.WishlistStoreTest"`
Expected: FAIL (unresolved references).

- [ ] **Step 3: Implement the interfaces and `WishlistStore` in `commonMain`**

`KeyValueStore.kt` and `SecureTokenStore.kt` exactly as in Interfaces. `WishlistStore` persists a JSON array under key `"wishlist_slugs"` using `kotlinx.serialization.json.Json`; `slugs` is a `MutableStateFlow<Set<String>>`; `toggle` updates the flow and writes through.

- [ ] **Step 4: Implement the Android actuals**

`DataStoreKeyValueStore(context: Context)` uses `preferencesDataStore(name = "mpinge_prefs")` (top-level `val Context.mpingeDataStore by preferencesDataStore("mpinge_prefs")`) with `stringPreferencesKey(key)`.

`KeystoreSecureTokenStore(kv: KeyValueStore)`:
- Key alias `"mpinge_auth_token"` in `AndroidKeyStore`, AES/GCM/NoPadding, 256-bit.
- `setToken`: generate a fresh 12-byte IV per write, encrypt, store `Base64(iv) + ":" + Base64(ciphertext)` under key `"auth_token_enc"` via `kv`.
- `getToken`: read, split, decrypt with the IV; on any failure return null and remove the entry.
- Key generation must be idempotent (check `containsAlias` first).

- [ ] **Step 5: Implement the iOS stubs**

`KeyValueStore.ios.kt`: `class NSUserDefaultsKeyValueStore : KeyValueStore` backed by `NSUserDefaults.standardUserDefaults`. `SecureTokenStore.ios.kt`: `class KeychainSecureTokenStore : SecureTokenStore` with in-memory storage and a `// TODO(iOS): Keychain` comment (iOS is not built in v1; the file must compile on macOS).

- [ ] **Step 6: Write the Keystore instrumented test**

`KeystoreSecureTokenStoreTest.kt`:

```kotlin
package com.mpinge.boutique.data.local

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class KeystoreSecureTokenStoreTest {
    @Test fun token_round_trips_and_clears() = runTest {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val kv = DataStoreKeyValueStore(context)
        val store = KeystoreSecureTokenStore(kv)
        store.setToken("jwt-abc-123")
        assertEquals("jwt-abc-123", store.getToken())
        store.setToken(null)
        assertNull(store.getToken())
    }
}
```

- [ ] **Step 7: Run both test suites**

Run: `cd mobile; .\gradlew.bat :composeApp:testDebugUnitTest`
Expected: PASS (wishlist).

With the emulator running: `.\gradlew.bat :composeApp:connectedDebugAndroidTest`
Expected: PASS (Keystore round-trip).

- [ ] **Step 8: Commit**

```bash
git add mobile
git commit -m "feat(mobile): local storage and keystore-backed token store"
```

---

### Task 4: API client core

**Files:**
- Create: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/data/api/ApiConfig.kt`, `ApiError.kt`, `MpingeHttp.kt`, `MpingeApi.kt`, `dto/StorefrontConfig.kt`
- Create: `mobile/composeApp/src/androidMain/kotlin/com/mpinge/boutique/data/api/ApiConfig.android.kt`
- Create: `mobile/composeApp/src/iosMain/kotlin/com/mpinge/boutique/data/api/ApiConfig.ios.kt`
- Test: `mobile/composeApp/src/commonTest/kotlin/com/mpinge/boutique/data/api/MpingeApiTest.kt`

**Interfaces:**
- Produces:
  - `expect object ApiConfig { val baseUrl: String }`
  - `class ApiError(val status: Int, message: String) : Exception(message)`
  - `fun createMpingeHttpClient(engine: HttpClientEngine, tokenProvider: suspend () -> String?, cartSessionProvider: suspend () -> String?, onCartSession: suspend (String) -> Unit): HttpClient`
  - `class MpingeApi(client: HttpClient, baseUrl: String = ApiConfig.baseUrl) { suspend fun storefrontConfig(): StorefrontConfig }`
  - `@Serializable data class StorefrontConfig(@SerialName("stripe_enabled") val stripeEnabled: Boolean = false, @SerialName("delivery_adapter") val deliveryAdapter: String = "mock")`

- [ ] **Step 1: Write the failing API client tests**

`MpingeApiTest.kt`:

```kotlin
package com.mpinge.boutique.data.api

import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.client.engine.mock.respondError
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import kotlinx.coroutines.test.runTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertTrue

class MpingeApiTest {
    private var lastAuth: String? = null
    private val capturedCartSessions = mutableListOf<String>()

    private fun api(engine: MockEngine) = MpingeApi(
        client = createMpingeHttpClient(
            engine = engine,
            tokenProvider = { "test-token" },
            cartSessionProvider = { "cart-123" },
            onCartSession = { capturedCartSessions += it },
        ),
        baseUrl = "http://test/api/v1",
    )

    @Test fun sends_bearer_token_and_cart_session() = runTest {
        val engine = MockEngine { request ->
            lastAuth = request.headers[HttpHeaders.Authorization]
            assertEquals("cart-123", request.headers["X-Cart-Session"])
            respond("""{"stripe_enabled":false,"delivery_adapter":"mock"}""", HttpStatusCode.OK,
                headersOf(HttpHeaders.ContentType, "application/json"))
        }
        api(engine).storefrontConfig()
        assertEquals("Bearer test-token", lastAuth)
    }

    @Test fun captures_cart_session_from_response() = runTest {
        val engine = MockEngine {
            respond("""{"stripe_enabled":true,"delivery_adapter":"pep"}""", HttpStatusCode.OK,
                headersOf(HttpHeaders.ContentType, "application/json", "X-Cart-Session", "new-session"))
        }
        api(engine).storefrontConfig()
        assertEquals(listOf("new-session"), capturedCartSessions)
    }

    @Test fun error_carries_status_and_detail() = runTest {
        val engine = MockEngine {
            respond("""{"detail":"Invalid email or password."}""", HttpStatusCode.Unauthorized,
                headersOf(HttpHeaders.ContentType, "application/json"))
        }
        val error = assertFailsWith<ApiError> { api(engine).storefrontConfig() }
        assertEquals(401, error.status)
        assertEquals("Invalid email or password.", error.message)
    }

    @Test fun storefront_config_maps_snake_case_json() = runTest {
        val engine = MockEngine {
            respond("""{"settings":{},"stripe_enabled":true,"delivery_adapter":"pep"}""", HttpStatusCode.OK,
                headersOf(HttpHeaders.ContentType, "application/json"))
        }
        val config = api(engine).storefrontConfig()
        assertTrue(config.stripeEnabled)
        assertEquals("pep", config.deliveryAdapter)
    }
}
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd mobile; .\gradlew.bat :composeApp:testDebugUnitTest --tests "com.mpinge.boutique.data.api.MpingeApiTest"`
Expected: FAIL (unresolved references).

- [ ] **Step 3: Implement `ApiConfig`, `ApiError`, and `MpingeHttp`**

- `ApiConfig.kt` (expect object with `val baseUrl: String`); Android actual: `actual val baseUrl: String = BuildConfig.API_BASE_URL`; iOS actual: `"http://localhost:8000/api/v1"`.
- `ApiError.kt` as in Interfaces.
- `createMpingeHttpClient`: `HttpClient(engine) { install(ContentNegotiation) { json(Json { ignoreUnknownKeys = true; isLenient = true }) }; expectSuccess = false }`, then install an `HttpSend` interceptor that appends `Authorization: Bearer <token>` when the token exists and `X-Cart-Session` when the cart session exists, and after `execute(request)` reads `call.response.headers["X-Cart-Session"]` and forwards it to `onCartSession`.

- [ ] **Step 4: Implement `MpingeApi` with error mapping**

```kotlin
class MpingeApi(private val client: HttpClient, private val baseUrl: String = ApiConfig.baseUrl) {
    suspend fun storefrontConfig(): StorefrontConfig =
        client.get("$baseUrl/storefront/config").parse<StorefrontConfig>()

    private suspend inline fun <reified T> HttpResponse.parse(): T {
        if (status.isSuccess()) return body()
        val detail = runCatching { body<ErrorBody>().detail }.getOrNull()
        throw ApiError(status.value, detail ?: "Request failed (${status.value})")
    }
}
@Serializable private data class ErrorBody(val detail: String? = null)
```
(If the inline accessor trips visibility, make `parse` a non-inline `suspend fun <T> HttpResponse.parse(deserializer: DeserializationStrategy<T>): T` using `body(deserializer)`.)

- [ ] **Step 5: Run the tests**

Run: `cd mobile; .\gradlew.bat :composeApp:testDebugUnitTest --tests "com.mpinge.boutique.data.api.MpingeApiTest"`
Expected: PASS (4 tests).

- [ ] **Step 6: Commit**

```bash
git add mobile
git commit -m "feat(mobile): Ktor API client with auth and cart session headers"
```

---

### Task 5: Navigation shell (4 tabs)

**Files:**
- Create: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/navigation/Routes.kt`, `MpingeNavHost.kt`, `TabBar.kt`
- Create: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/design/components/PlaceholderScreen.kt`
- Create: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/ui/home/HomeScreen.kt`, `ui/shop/ShopScreen.kt`, `ui/bag/BagScreen.kt`, `ui/account/AccountScreen.kt`

**Interfaces:**
- Produces: `@Serializable object HomeRoute`, `ShopRoute`, `BagRoute`, `AccountRoute`; `@Composable fun MpingeNavHost(navController: NavHostController = rememberNavController())`; `@Composable fun MpingeTabBar(selected: Any, onSelect: (Any) -> Unit)`; `@Composable fun PlaceholderScreen(title: String, subtitle: String)`.

- [ ] **Step 1: Implement the routes and tab bar**

`Routes.kt`: four `@Serializable data object`s. `TabBar.kt`: `NavigationBar` styled with `MpingeColors.Surface` container, selected icon/label `Rose`, unselected `InkMuted`; icons `Icons.Outlined.Home`, `Icons.Outlined.ShoppingBag`, `Icons.Outlined.ShoppingCart` (Bag), `Icons.Outlined.Person`.

`MpingeNavHost.kt`:

```kotlin
@Composable
fun MpingeNavHost(navController: NavHostController = rememberNavController()) {
    val backStack by navController.currentBackStackEntryAsState()
    val currentDestination = backStack?.destination
    Scaffold(
        containerColor = MpingeColors.Canvas,
        bottomBar = {
            MpingeTabBar(
                selected = currentDestination?.let { dest ->
                    listOf(HomeRoute, ShopRoute, BagRoute, AccountRoute)
                        .firstOrNull { dest.hasRoute(it::class) }
                } ?: HomeRoute,
                onSelect = { route ->
                    navController.navigate(route) {
                        popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                        launchSingleTop = true
                        restoreState = true
                    }
                },
            )
        },
    ) { padding ->
        NavHost(
            navController = navController,
            startDestination = HomeRoute,
            modifier = Modifier.padding(padding),
        ) {
            composable<HomeRoute> { HomeScreen() }
            composable<ShopRoute> { ShopScreen() }
            composable<BagRoute> { BagScreen() }
            composable<AccountRoute> { AccountScreen() }
        }
    }
}
```

Each screen calls `PlaceholderScreen("Home", "The boutique, reimagined for mobile.")` etc. `PlaceholderScreen` shows a Cormorant `displayMedium` title, a Josefin caption, and a hairline `Border` rule.

- [ ] **Step 2: Point `App()` at the shell**

`App.kt`: `MpingeTheme { MpingeNavHost() }`.

- [ ] **Step 3: Build and verify on the emulator**

Run: `cd mobile; .\gradlew.bat :composeApp:installDebug`, relaunch, then for each tab tap its bottom-bar item and capture a screenshot:
`& "$env:ANDROID_HOME\platform-tools\adb.exe" exec-out screencap -p > mobile/screenshots/m0-tab-home.png` (repeat for shop, bag, account).
Expected: each tab shows its placeholder and the selected tab is rose-colored; back behavior returns to Home.

- [ ] **Step 4: Commit**

```bash
git add mobile
git commit -m "feat(mobile): four-tab navigation shell"
```

---

### Task 6: Koin dependency injection

**Files:**
- Create: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/di/AppModule.kt`
- Create: `mobile/composeApp/src/androidMain/kotlin/com/mpinge/boutique/MpingeApplication.kt`, `di/PlatformModule.android.kt`
- Create: `mobile/composeApp/src/iosMain/kotlin/com/mpinge/boutique/di/PlatformModule.ios.kt`
- Modify: `mobile/composeApp/src/androidMain/AndroidManifest.xml` (add `android:name=".MpingeApplication"`)
- Test: `mobile/composeApp/src/commonTest/kotlin/com/mpinge/boutique/di/AppModuleTest.kt`

**Interfaces:**
- Produces: `fun appModule(engine: HttpClientEngine, keyValueStore: KeyValueStore, secureTokenStore: SecureTokenStore): Module`; `expect fun platformModule(): Module`; `class MpingeApplication : Application` calling `startKoin { androidContext(this@MpingeApplication); modules(appModule(...), platformModule()) }`.

- [ ] **Step 1: Write the failing DI test**

```kotlin
package com.mpinge.boutique.di

import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.local.KeyValueStore
import com.mpinge.boutique.data.local.SecureTokenStore
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import org.koin.dsl.koinApplication
import kotlin.test.Test
import kotlin.test.assertNotNull

class AppModuleTest {
    @Test fun api_is_resolvable_with_fake_bindings() {
        val koin = koinApplication {
            modules(appModule(
                engine = MockEngine { respond("""{}""", HttpStatusCode.OK, headersOf(HttpHeaders.ContentType, "application/json")) },
                keyValueStore = object : KeyValueStore {
                    override suspend fun getString(key: String): String? = null
                    override suspend fun putString(key: String, value: String?) {}
                    override suspend fun remove(key: String) {}
                },
                secureTokenStore = object : SecureTokenStore {
                    override suspend fun getToken(): String? = null
                    override suspend fun setToken(token: String?) {}
                },
            ))
        }.koin
        assertNotNull(koin.get<MpingeApi>())
    }
}
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd mobile; .\gradlew.bat :composeApp:testDebugUnitTest --tests "com.mpinge.boutique.di.AppModuleTest"`
Expected: FAIL (unresolved reference `appModule`).

- [ ] **Step 3: Implement `di/AppModule.kt`**

```kotlin
fun appModule(engine: HttpClientEngine, keyValueStore: KeyValueStore, secureTokenStore: SecureTokenStore): Module = module {
    single { createMpingeHttpClient(engine, { secureTokenStore.getToken() }, { keyValueStore.getString("cart_session") }, { keyValueStore.putString("cart_session", it) }) }
    single { MpingeApi(get()) }
    single { WishlistStore(keyValueStore) }
}
```

- [ ] **Step 4: Implement the platform modules and Application**

Android `platformModule()`: binds `KeyValueStore` → `DataStoreKeyValueStore(androidContext())`, `SecureTokenStore` → `KeystoreSecureTokenStore(get())`, `HttpClientEngine` → `OkHttp.create()`; registers `HomeViewModel` if introduced. iOS `platformModule()`: `NSUserDefaultsKeyValueStore`, `KeychainSecureTokenStore`, `Darwin.create()`.

`MpingeApplication.onCreate` starts Koin as in Interfaces. Add `android:name=".MpingeApplication"` to the manifest application tag.

- [ ] **Step 5: Run tests and build**

Run: `cd mobile; .\gradlew.bat :composeApp:testDebugUnitTest --tests "com.mpinge.boutique.di.AppModuleTest"` → PASS.
Then `.\gradlew.bat :composeApp:assembleDebug` → BUILD SUCCESSFUL.

- [ ] **Step 6: Commit**

```bash
git add mobile
git commit -m "feat(mobile): Koin DI wiring"
```

---

### Task 7: M0 assembly and verification

**Files:**
- Modify: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/App.kt`
- Modify: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/di/AppModule.kt`
- Modify: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/ui/home/HomeScreen.kt`
- Create: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/ui/home/HomeViewModel.kt`
- Delete: `mobile/composeApp/src/commonMain/kotlin/com/mpinge/boutique/ui/DesignGallery.kt`

**Interfaces:**
- Produces: `class HomeViewModel(private val api: MpingeApi) : ViewModel() { val connection: StateFlow<HomeConnection>; fun refresh() }` with `sealed interface HomeConnection { data object Loading; data class Connected(val deliveryAdapter: String); data class Failed(val message: String) }`.

- [ ] **Step 1: Implement `HomeViewModel` and register it**

It calls `api.storefrontConfig()` in `init` and maps success/failure to `HomeConnection` (a StateFlow). No test for this thin mapping beyond the existing API client tests. Add `viewModel { HomeViewModel(get()) }` to `appModule` and the `org.koin.core.module.dsl.viewModel` import.

- [ ] **Step 2: Show the connection state on the Home placeholder**

`HomeScreen` resolves `HomeViewModel` via `koinViewModel<HomeViewModel>()` and shows `Connected` → "Atelier online · <adapter> delivery", `Failed` → the error message with a Retry button, `Loading` → "Connecting…". Keep the Cormorant title above it.

- [ ] **Step 3: Delete the gallery and finalize `App()`**

`App.kt` is `MpingeTheme { MpingeNavHost() }`.

- [ ] **Step 4: Run the full verification**

Backend up: from the repo root `.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000` (background). Emulator running. Then:

```powershell
cd mobile
.\gradlew.bat :composeApp:testDebugUnitTest
.\gradlew.bat :composeApp:installDebug
& "$env:ANDROID_HOME\platform-tools\adb.exe" shell am start -n com.mpinge.boutique/.MainActivity
```
Expected: all unit tests PASS; app shows Home with "Atelier online" (proving DI → API → backend over `10.0.2.2`), all 4 tabs navigate, fonts render.

- [ ] **Step 5: Commit M0**

```bash
git add mobile
git commit -m "feat(mobile): M0 foundation complete"
```
