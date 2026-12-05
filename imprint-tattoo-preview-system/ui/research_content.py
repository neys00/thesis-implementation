TPS_OUTPUTS = [
    {"region": "Arms", "planned": 18012, "complete": 15168},
    {"region": "Legs", "planned": 13272, "complete": 12800},
    {"region": "Back", "planned": 15642, "complete": 12087},
]

TPS_PLANNED_TOTAL = sum(row["planned"] for row in TPS_OUTPUTS)
TPS_COMPLETE_TOTAL = sum(row["complete"] for row in TPS_OUTPUTS)
TPS_COMPLETION_RATE = round(TPS_COMPLETE_TOTAL / TPS_PLANNED_TOTAL * 100, 2)

UNET_PARTITIONS = [
    {"partition": "Training", "original": 420, "samples": 2520},
    {"partition": "Validation", "original": 90, "samples": 90},
    {"partition": "Testing", "original": 90, "samples": 90},
]

CYCLEGAN_PARTITIONS = [
    {"partition": "Training", "domain_a": 27887, "domain_b": 420},
    {"partition": "Validation", "domain_a": 6084, "domain_b": 90},
    {"partition": "Testing", "domain_a": 6084, "domain_b": 90},
]

RESEARCH_CONTENT = {
    "study_title": (
        "A Hybrid Tattoo Preview System Based on 2D Geometric Warping, "
        "CycleGAN Translation, and Distributional Similarity Evaluation"
    ),
    "intro": (
        "A flat tattoo design changes shape and appearance when placed on skin. "
        "This study asks whether geometric warping can place the design on a photograph "
        "and whether learned translation brings those previews closer to real tattoo photographs."
    ),
    "methods": [
        ("Image and mask preprocessing", "Resize images and masks to 256 × 256 using bicubic interpolation for images "
         "and nearest-neighbor interpolation for masks. Normalize segmentation pixels to [0, 1] and binarize masks."),
        ("U-Net foreground extraction", "Train U-Net for 50 epochs with combined binary cross-entropy and Dice loss. "
         "Compare predicted tattoo foregrounds with hand-annotated masks on unaugmented test images."),
        ("Thin-plate spline placement", "Use placement polygons, back guide points and a 7 × 7 TPS control grid to deform "
         "the design and mask. Inverse mapping and grayscale darkening produce the baseline composite. "
         "The batch experiment used matched annotation masks. Their provenance as U-Net predictions was unconfirmed."),
        ("Unpaired CycleGAN translation", "Learn between unpaired TPS previews (Domain A) and real tattoo photographs "
         "(Domain B). Two six-block ResNet generators and two 70 × 70 PatchGAN discriminators were "
         "trained with batch size one and Adam at 0.0001. Training resumed at 7,000 iterations "
         "and completed 8,222 of 20,000 planned additional iterations."),
        ("Studio comparison and export", "In the application, select a body region and adjust position, size, rotation "
         "and opacity. Generation produces a TPS composite and an assisted preview using two forward "
         "translation calls and pigment integration. Compare the previews and export either at photo dimensions."),
    ],
    "functional_results": [
        ("Primary workflows", "15/15", "100%", "Five cases each on arms, legs and backs. All nine workflow checks passed in every case."),
        ("Additional scenarios", "7/7", "100%", "Missing or invalid inputs, empty foreground, placement reset and repeat generation. Same-session input replacement was excluded."),
    ],
    "distribution_rows": [
        ("A → B", "TPS baseline", "218.1487", "0.062114", "0.006669"),
        ("A → B", "Translated preview", "265.4254", "0.101070", "0.007647"),
        ("B → A", "Real-image baseline", "218.1487", "0.064338", "0.005423"),
        ("B → A", "Translated photograph", "266.0281", "0.103038", "0.006019"),
    ],
    "evaluation": [
        ("Dice & IoU", "How much does the predicted ink mask overlap the annotation? Dice divides twice the shared area by the sum of both areas. IoU divides the shared area by their union. Both reach one for identical nonempty masks."),
        ("SSIM & PSNR", "How closely does a round trip recover its input? SSIM compares local luminance, contrast and structure. PSNR measures pixel reconstruction error on a decibel scale. Higher scores indicate closer recovery after both generators."),
        ("FID & KID", "How close are two image collections in Inception-v3 feature space? FID compares feature means and covariances. KID estimates a kernel-based discrepancy. Lower values indicate closer distributions within this comparison."),
        ("Functional testing", "Can a user complete the workflow? Each case checks upload, extraction, placement, generation, comparison and export against expected behavior. The pass rate measures execution under the tested conditions."),
    ],
    "kpis": [
        {
            "label": "Mean Dice coefficient",
            "display": "0.8823",
        },
        {
            "label": "Mean intersection over union",
            "display": "0.8209",
        },
        {
            "label": "Complete TPS output sets",
            "display": f"{TPS_COMPLETE_TOTAL:,}",
        },
        {
            "label": "TPS batch completion rate",
            "display": f"{TPS_COMPLETION_RATE:.2f}%",
        },
    ],
    "distribution_interpretation": (
        "On this held-out set, the TPS previews were closer to real tattoo "
        "photographs in Inception feature space. Both distances increased "
        "after CycleGAN translation."
    ),
    "qualitative_findings": (
        "Translated outputs exhibited changes in coloration, skin texture, and "
        "tattoo definition, with inconsistencies observed in fine details."
    ),
    "segmentation": {
        "epochs": 50,
        "test_images": 90,
        "mean_dice": 0.8823,
        "dice_std": 0.1727,
        "mean_iou": 0.8209,
        "iou_std": 0.2071,
        "interpretation": (
            "The model demonstrated substantial segmentation overlap, although "
            "performance varied across complex boundaries, low-contrast designs, "
            "and small foreground regions."
        ),
    },
    "tps_outputs": TPS_OUTPUTS,
    "tps_totals": {
        "planned": TPS_PLANNED_TOTAL,
        "complete": TPS_COMPLETE_TOTAL,
        "completion_rate": TPS_COMPLETION_RATE,
    },
    "cyclegan_reconstruction": [
        {"metric": "Mean cycle SSIM", "domain_a": "0.8530", "domain_b": "0.7011"},
        {"metric": "Mean cycle PSNR", "domain_a": "20.3684 dB", "domain_b": "18.6262 dB"},
    ],
    "limitations": [
        {
            "title": "Supported body regions",
            "description": (
                "The study focuses on arm, leg, and back images with sufficiently "
                "visible placement regions."
            ),
        },
        {
            "title": "Static 2D images",
            "description": (
                "The system does not simulate body movement, dynamic posture "
                "changes, or real-time body tracking."
            ),
        },
        {
            "title": "Skin characteristics",
            "description": (
                "The system does not fully reproduce skin texture, tone variation, "
                "pores, wrinkles, moles, or scars."
            ),
        },
        {
            "title": "Segmentation limitations",
            "description": (
                "Extraction performance varies across complex, low-contrast, and "
                "small tattoo regions."
            ),
        },
        {
            "title": "Geometric validation",
            "description": (
                "TPS output completeness and mask integrity do not directly "
                "establish anatomical placement accuracy."
            ),
        },
        {
            "title": "Translation limitations",
            "description": (
                "CycleGAN may change tattoo definition, coloration, and surrounding "
                "skin characteristics."
            ),
        },
        {
            "title": "Dataset imbalance",
            "description": (
                "Differences in sample counts between TPS previews and real tattoo "
                "photographs may affect translation performance."
            ),
        },
        {
            "title": "End-to-end validation",
            "description": (
                "The functional cases establish operational feasibility. Anatomical accuracy, "
                "perceived realism and broader reliability require separate validation."
            ),
        },
    ],
    "dataset": {
        "sources": [
            "NTU Tattoo Dataset — source tattoo images",
            "Images.cv Arm Image Classification Dataset — target arm images",
            "Images.cv Leg Image Classification Dataset — target leg images",
            "Roboflow Universe Body Back Dataset — target back images",
        ],
        "unet_partitions": UNET_PARTITIONS,
        "unet_totals": {
            "original": sum(row["original"] for row in UNET_PARTITIONS),
            "samples": sum(row["samples"] for row in UNET_PARTITIONS),
        },
        "cyclegan_partitions": CYCLEGAN_PARTITIONS,
        "cyclegan_totals": {
            "domain_a": sum(row["domain_a"] for row in CYCLEGAN_PARTITIONS),
            "domain_b": sum(row["domain_b"] for row in CYCLEGAN_PARTITIONS),
        },
        "resolution": "256 × 256",
        "regions": "Arms / Legs / Back",
        "training_approach": "Unpaired image-to-image translation",
        "augmentation_note": "Augmentation was applied only to the U-Net training partition.",
    },
    "citations": [
        {
            "key": "ronneberger2015unet",
            "type": "inproceedings",
            "title": "U-Net: Convolutional Networks for Biomedical Image Segmentation",
            "authors": "Ronneberger, Fischer, and Brox",
            "venue": "MICCAI",
            "year": 2015,
            "url": "https://doi.org/10.1007/978-3-319-24574-4_28",
            "bibtex_fields": {
                "title": "U-Net: Convolutional Networks for Biomedical Image Segmentation",
                "author": "Ronneberger, Olaf and Fischer, Philipp and Brox, Thomas",
                "booktitle": "Medical Image Computing and Computer-Assisted Intervention",
                "year": 2015,
                "doi": "10.1007/978-3-319-24574-4_28",
            },
        },
        {
            "key": "nie2024coupledtps",
            "type": "article",
            "title": (
                "Semi-Supervised Coupled Thin-Plate Spline Model for Rotation "
                "Correction and Beyond"
            ),
            "authors": "Nie et al.",
            "venue": "IEEE Transactions on Pattern Analysis and Machine Intelligence",
            "year": 2024,
            "url": "https://doi.org/10.1109/TPAMI.2024.3417024",
            "bibtex_fields": {
                "title": (
                    "Semi-Supervised Coupled Thin-Plate Spline Model for Rotation "
                    "Correction and Beyond"
                ),
                "author": "Nie and others",
                "journal": "IEEE Transactions on Pattern Analysis and Machine Intelligence",
                "year": 2024,
                "doi": "10.1109/TPAMI.2024.3417024",
            },
        },
        {
            "key": "zhu2017cyclegan",
            "type": "inproceedings",
            "title": "Unpaired Image-to-Image Translation Using Cycle-Consistent Adversarial Networks",
            "authors": "Zhu, Park, Isola, and Efros",
            "venue": "ICCV",
            "year": 2017,
            "url": "https://doi.org/10.1109/ICCV.2017.244",
            "bibtex_fields": {
                "title": "Unpaired Image-to-Image Translation Using Cycle-Consistent Adversarial Networks",
                "author": (
                    "Zhu, Jun-Yan and Park, Taesung and Isola, Phillip and "
                    "Efros, Alexei A."
                ),
                "booktitle": "Proceedings of the IEEE International Conference on Computer Vision",
                "year": 2017,
                "doi": "10.1109/ICCV.2017.244",
            },
        },
        {
            "key": "heusel2017fid",
            "type": "inproceedings",
            "title": "GANs Trained by a Two Time-Scale Update Rule Converge to a Local Nash Equilibrium",
            "authors": "Heusel et al.",
            "venue": "NeurIPS",
            "year": 2017,
            "url": "https://arxiv.org/abs/1706.08500",
            "bibtex_fields": {
                "title": "GANs Trained by a Two Time-Scale Update Rule Converge to a Local Nash Equilibrium",
                "author": "Heusel and others",
                "booktitle": "Advances in Neural Information Processing Systems",
                "year": 2017,
                "eprint": "1706.08500",
                "archivePrefix": "arXiv",
            },
        },
        {
            "key": "binkowski2018kid",
            "type": "inproceedings",
            "title": "Demystifying MMD GANs",
            "authors": "Bińkowski et al.",
            "venue": "ICLR",
            "year": 2018,
            "url": "https://arxiv.org/abs/1801.01401",
            "bibtex_fields": {
                "title": "Demystifying MMD GANs",
                "author": "Bi{\\'n}kowski and others",
                "booktitle": "International Conference on Learning Representations",
                "year": 2018,
                "eprint": "1801.01401",
                "archivePrefix": "arXiv",
            },
        },
    ],
}
