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

METHOD_RESULTS = [
    {"name": "TPS baseline", "fid": 218.1487, "kid": 0.062114, "tone": "baseline"},
    {
        "name": "CycleGAN-translated",
        "fid": 265.4254,
        "kid": 0.101070,
        "tone": "neutral",
    },
]

RESEARCH_CONTENT = {
    "study_title": (
        "A Hybrid Tattoo Preview System Based on 2D Geometric Warping, "
        "CycleGAN Translation, and Distributional Similarity Evaluation"
    ),
    "intro": (
        "A hybrid approach to digital tattoo visualization through segmentation, "
        "geometric warping, and image-to-image translation."
    ),
    "methods": [
        {
            "step": "01 / 03",
            "name": "Extract",
            "title": "U-Net-based tattoo segmentation",
            "description": (
                "A U-Net semantic segmentation model separates tattoo ink from "
                "surrounding skin in real tattoo images. Its binary mask identifies "
                "the foreground for subsequent geometric transformation."
            ),
            "tags": ["U-Net", "Binary mask", "Semantic segmentation"],
        },
        {
            "step": "02 / 03",
            "name": "Warp",
            "title": "Thin-Plate Spline transformation",
            "description": (
                "TPS adapts a tattoo design to a designated placement region. "
                "The implementation uses a 7 × 7 control grid, inverse-coordinate "
                "mapping, annotated placement regions, and grayscale darkening "
                "for the initial composite."
            ),
            "tags": ["TPS", "7 × 7 control grid", "2D warping"],
        },
        {
            "step": "03 / 03",
            "name": "Translate",
            "title": "CycleGAN image-to-image translation",
            "description": (
                "CycleGAN performs unpaired translation between TPS-generated "
                "tattoo previews and real tattoo photographs to investigate "
                "visual appearance refinement."
            ),
            "tags": ["Unpaired translation", "Cycle consistency", "Adversarial learning"],
        },
    ],
    "kpis": [
        {
            "label": "Mean Dice coefficient",
            "value": 0.8823,
            "display": "0.8823",
            "decimals": 4,
            "suffix": "",
        },
        {
            "label": "Mean intersection over union",
            "value": 0.8209,
            "display": "0.8209",
            "decimals": 4,
            "suffix": "",
        },
        {
            "label": "Complete TPS output sets",
            "value": TPS_COMPLETE_TOTAL,
            "display": f"{TPS_COMPLETE_TOTAL:,}",
            "decimals": 0,
            "suffix": "",
        },
        {
            "label": "TPS batch completion rate",
            "value": TPS_COMPLETION_RATE,
            "display": f"{TPS_COMPLETION_RATE:.2f}%",
            "decimals": 2,
            "suffix": "%",
        },
    ],
    "method_results": METHOD_RESULTS,
    "metric_descriptions": {
        "fid": {
            "name": "Fréchet Inception Distance",
            "short": "FID",
            "description": (
                "Compares feature distributions; lower values indicate closer "
                "distributional similarity for the evaluated sets."
            ),
        },
        "kid": {
            "name": "Kernel Inception Distance",
            "short": "KID",
            "description": (
                "Estimates feature-distribution distance; lower values indicate "
                "closer distributional similarity for the evaluated sets."
            ),
        },
    },
    "distribution_interpretation": (
        "Under the evaluated conditions, TPS-generated tattoo previews obtained "
        "lower FID and KID scores than CycleGAN-translated outputs. The findings "
        "indicate that CycleGAN translation did not improve distributional "
        "similarity relative to the TPS baseline."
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
        {"metric": "Mean cycle SSIM", "domain_a": 0.8530, "domain_b": 0.7011},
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
                "Component-level results do not independently establish the "
                "integrated system's effectiveness. TPS experiments used "
                "annotation-directory masks not confirmed to be exported "
                "U-Net predictions."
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
