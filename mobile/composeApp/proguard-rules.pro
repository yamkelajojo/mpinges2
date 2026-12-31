# Release shrink/obfuscate rules for the Mpinge Compose app.
#
# Ktor, kotlinx.serialization and Compose rely on names that R8 cannot see
# through, so they are kept. Add specific rules here when a release crash names
# a stripped class.

-keepattributes *Annotation*, Signature, InnerClasses, EnclosingMethod

# kotlinx.serialization
-keepclassmembers class ** {
    @kotlinx.serialization.Serializable *;
}
-keep,includedescriptorclasses class **$$serializer { *; }
-keepclassmembers class ** {
    *** Companion;
}
-keepclasseswithmembers class ** {
    kotlinx.serialization.KSerializer serializer(...);
}
-dontwarn kotlinx.serialization.**

# Ktor
-dontwarn io.ktor.**
-keep class io.ktor.** { *; }

# Compose
-dontwarn androidx.compose.**
