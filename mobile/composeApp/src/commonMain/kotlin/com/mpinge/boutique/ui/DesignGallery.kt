package com.mpinge.boutique.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens

private val swatches = listOf(
    "Canvas" to MpingeColors.Canvas,
    "Stone" to MpingeColors.Stone,
    "StoneDeep" to MpingeColors.StoneDeep,
    "Blush" to MpingeColors.Blush,
    "BlushSoft" to MpingeColors.BlushSoft,
    "Surface" to MpingeColors.Surface,
    "Ink" to MpingeColors.Ink,
    "InkSoft" to MpingeColors.InkSoft,
    "InkMuted" to MpingeColors.InkMuted,
    "Rose" to MpingeColors.Rose,
    "RoseHover" to MpingeColors.RoseHover,
    "RoseDust" to MpingeColors.RoseDust,
    "RoseVivid" to MpingeColors.RoseVivid,
    "Velvet" to MpingeColors.Velvet,
    "VelvetSoft" to MpingeColors.VelvetSoft,
    "Border" to MpingeColors.Border,
    "BorderStrong" to MpingeColors.BorderStrong,
    "Gold" to MpingeColors.Gold,
)

private fun Color.hexLabel(): String =
    "#" + listOf(red, green, blue).joinToString("") { ((it * 255).toInt()).toString(16).padStart(2, '0').uppercase() }

@Composable
fun DesignGallery() {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MpingeColors.Canvas)
            .verticalScroll(rememberScrollState())
            .padding(MpingeDimens.Gutter),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text("Mpinge", style = MaterialTheme.typography.displayLarge, color = MpingeColors.Ink)
        Text("THE ATELIER · AW '26", style = MaterialTheme.typography.labelLarge, color = MpingeColors.Rose)
        Text(
            "Editorial serif for display, quiet sans for interface.",
            style = MaterialTheme.typography.bodyLarge,
            color = MpingeColors.InkSoft,
        )
        Text("Cormorant Garamond 300 italic", style = MaterialTheme.typography.headlineMedium.copy(fontStyle = androidx.compose.ui.text.font.FontStyle.Italic), color = MpingeColors.Ink)

        swatches.forEach { (name, color) ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(
                    modifier = Modifier
                        .size(40.dp)
                        .clip(RoundedCornerShape(MpingeDimens.CardRadius))
                        .background(color),
                ) {}
                Column(modifier = Modifier.padding(start = 12.dp)) {
                    Text(name, style = MaterialTheme.typography.titleMedium, color = MpingeColors.Ink)
                    Text(color.hexLabel(), style = MaterialTheme.typography.labelSmall, color = MpingeColors.InkMuted)
                }
            }
        }

        Column(modifier = Modifier.fillMaxWidth().height(1.dp).background(MpingeColors.Border)) {}
        Text("Body large · Josefin Sans 300", style = MaterialTheme.typography.bodyLarge, color = MpingeColors.Ink)
        Text("LABEL LARGE · TRACKED CAPS", style = MaterialTheme.typography.labelLarge, color = MpingeColors.Ink)
    }
}
