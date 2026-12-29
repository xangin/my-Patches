/* Derived from Nich87/nich87-patches v1.14.0 (GPL-3.0).
 * https://github.com/Nich87/nich87-patches/blob/v1.14.0/patches/src/main/kotlin/app/voidhack/patches/applemusic/SamsungRoutinesPatch.kt
 * Simon-Patches: isolate the receiver, enable by default, target stable 7.1.0 only.
 */
package app.voidhack.patches.applemusic

import app.morphe.patcher.patch.ApkFileType
import app.morphe.patcher.patch.AppTarget
import app.morphe.patcher.patch.Compatibility
import app.morphe.patcher.patch.bytecodePatch
import app.morphe.patcher.patch.resourcePatch

private val appleMusicCompatibility = Compatibility(
    name = "Apple Music",
    packageName = "com.apple.android.music",
    apkFileType = ApkFileType.APK,
    appIconColor = 0xFA243C,
    targets = listOf(AppTarget(version = "7.1.0", versionCode = 1635)),
)

private const val RECEIVER = "app.voidhack.extension.applemusic.routines.MediaButtonReceiver"
private const val MEDIA_BUTTON = "android.intent.action.MEDIA_BUTTON"

private val mediaButtonManifestPatch = resourcePatch {
    execute {
        document("AndroidManifest.xml").use { manifest ->
            val application = checkNotNull(
                manifest.documentElement.getElementsByTagName("application").item(0),
            )
            val receiver = manifest.createElement("receiver").apply {
                setAttribute("android:name", RECEIVER)
                setAttribute("android:exported", "true")
                appendChild(manifest.createElement("intent-filter").apply {
                    appendChild(manifest.createElement("action").apply {
                        setAttribute("android:name", MEDIA_BUTTON)
                    })
                })
            }
            application.appendChild(receiver)
        }
    }
}

@Suppress("unused")
val samsungRoutinesPatch = bytecodePatch(
    name = "Samsung Modes and Routines support",
    description = "Adds Apple Music to Samsung Modes and Routines' Play music action so a routine can resume the current playback queue.",
    default = true,
) {
    compatibleWith(appleMusicCompatibility)
    dependsOn(mediaButtonManifestPatch)
    extendWith("extensions/applemusic.mpe")
}
