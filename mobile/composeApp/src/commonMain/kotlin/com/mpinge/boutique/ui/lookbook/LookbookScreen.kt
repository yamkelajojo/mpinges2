package com.mpinge.boutique.ui.lookbook

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.ProductImage

data class LookbookChapter(
    val num: String,
    val title: String,
    val note: String,
    val slug: String,
    val piece: String,
)

val LookbookChapters = listOf(
    LookbookChapter(
        num = "01",
        title = "First Light in Rosebank",
        note = "Warm limestone arches meet liquid mulberry silk. Bias-cut drapery designed to catch the low Highveld sun.",
        slug = "amara-draped-silk-gown",
        piece = "Amara Draped Silk Gown",
    ),
    LookbookChapter(
        num = "02",
        title = "Nocturne in Plum Velvet",
        note = "Tailoring softened with a darkish rose undertone. Double-breasted structure built to carry from studio to supper.",
        slug = "zola-tailored-velvet-blazer",
        piece = "Zola Tailored Velvet Blazer",
    ),
    LookbookChapter(
        num = "03",
        title = "Quiet Coastal Linen",
        note = "Unbleached ivory flax washed to whisper softness. Effortless proportion for Camps Bay and Stellenbosch mornings.",
        slug = "lindiwe-ivory-linen-resort-set",
        piece = "Lindiwe Ivory Linen Resort Set",
    ),
    LookbookChapter(
        num = "04",
        title = "The Evening Column",
        note = "Obsidian matte crepe sculpted with invisible boning — restraint taken to its most luminous conclusion.",
        slug = "kaya-sculpted-crepe-gown",
        piece = "Kaya Sculpted Crepe Gown",
    ),
    LookbookChapter(
        num = "05",
        title = "Objects on Travertine",
        note = "Vegetable-tanned calfskin curved after the unfolding king protea, paired with hand-rolled blush silk twill.",
        slug = "protea-sculpted-calfskin-bag",
        piece = "Protea Sculpted Calfskin Bag",
    ),
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun LookbookScreen(
    onProductClick: (String) -> Unit,
    onBack: () -> Unit,
) {
    Scaffold(
        containerColor = MpingeColors.Canvas,
        topBar = {
            TopAppBar(
                title = { Text("Lookbook", style = MaterialTheme.typography.headlineMedium) },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(
                            Icons.AutoMirrored.Outlined.ArrowBack,
                            contentDescription = "Back",
                            tint = MpingeColors.Ink,
                        )
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MpingeColors.Canvas),
            )
        },
    ) { padding ->
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(horizontal = MpingeDimens.Gutter),
            verticalArrangement = Arrangement.spacedBy(28.dp),
        ) {
            item {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(
                        text = "EDITORIAL JOURNAL · AW '26",
                        style = MaterialTheme.typography.labelSmall,
                        color = MpingeColors.Rose,
                    )
                    Text(
                        text = "Dusk over stone",
                        style = MaterialTheme.typography.displayMedium,
                        color = MpingeColors.Ink,
                    )
                    Text(
                        text = "Five visual chapters photographed inside our imagined sanctuary of warm travertine, quiet shadows and muted darkish rose.",
                        style = MaterialTheme.typography.bodyLarge,
                        color = MpingeColors.InkSoft,
                    )
                }
            }

            items(LookbookChapters, key = { it.num }) { chapter ->
                Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
                    ProductImage(
                        url = null,
                        contentDescription = chapter.title,
                        modifier = Modifier.fillMaxWidth().height(240.dp),
                    )
                    Text(
                        text = "CHAPTER ${chapter.num}",
                        style = MaterialTheme.typography.labelSmall,
                        color = MpingeColors.InkMuted,
                    )
                    Text(
                        text = chapter.title,
                        style = MaterialTheme.typography.headlineMedium,
                        color = MpingeColors.Ink,
                    )
                    Text(
                        text = chapter.note,
                        style = MaterialTheme.typography.bodyLarge,
                        color = MpingeColors.InkSoft,
                    )
                    Text(
                        text = "FEATURED: ${chapter.piece.uppercase()}",
                        style = MaterialTheme.typography.labelSmall,
                        color = MpingeColors.InkMuted,
                    )
                    OutlinedButton(onClick = { onProductClick(chapter.slug) }) {
                        Text("Shop this look", style = MaterialTheme.typography.labelLarge)
                    }
                }
            }
        }
    }
}
