import torch
import torch.nn as nn
import torch.nn.functional as F


# DOUBLE CONVOLUTION

class DoubleConv(nn.Module):

    def __init__(
        self,
        in_channels,
        out_channels
    ):

        super().__init__()

        self.block = nn.Sequential(

            nn.Conv2d(
                in_channels,
                out_channels,
                kernel_size=3,
                padding=1,
                bias=False
            ),

            nn.BatchNorm2d(
                out_channels
            ),

            nn.ReLU(
                inplace=True
            ),

            nn.Conv2d(
                out_channels,
                out_channels,
                kernel_size=3,
                padding=1,
                bias=False
            ),

            nn.BatchNorm2d(
                out_channels
            ),

            nn.ReLU(
                inplace=True
            )
        )

    def forward(self, x):

        return self.block(x)


# ENCODER BLOCK

class EncoderBlock(nn.Module):

    def __init__(
        self,
        in_channels,
        out_channels
    ):

        super().__init__()

        self.conv = DoubleConv(
            in_channels,
            out_channels
        )

        self.pool = nn.MaxPool2d(
            kernel_size=2,
            stride=2
        )

    def forward(self, x):

        features = self.conv(x)

        pooled = self.pool(
            features
        )

        return features, pooled


# DECODER BLOCK

class DecoderBlock(nn.Module):

    def __init__(
        self,
        in_channels,
        skip_channels,
        out_channels
    ):

        super().__init__()

        self.upsample = nn.Upsample(
            scale_factor=2,
            mode="bilinear",
            align_corners=True
        )

        self.conv = DoubleConv(
            in_channels + skip_channels,
            out_channels
        )

    def forward(
        self,
        x,
        skip
    ):

        x = self.upsample(x)

        if x.shape[2:] != skip.shape[2:]:

            x = F.interpolate(
                x,
                size=skip.shape[2:],
                mode="bilinear",
                align_corners=True
            )

        x = torch.cat(
            [x, skip],
            dim=1
        )

        return self.conv(x)


# U-NET

class UNet(nn.Module):

    def __init__(
        self,
        in_channels=3,
        out_channels=1,
        features=(64, 128, 256, 512)
    ):

        super().__init__()

        self.encoders = nn.ModuleList()

        current_channels = (
            in_channels
        )

        for feature in features:

            self.encoders.append(
                EncoderBlock(
                    current_channels,
                    feature
                )
            )

            current_channels = feature

        self.bottleneck = DoubleConv(
            features[-1],
            features[-1] * 2
        )

        self.decoders = nn.ModuleList()

        reversed_features = list(
            reversed(features)
        )

        current_channels = (
            features[-1] * 2
        )

        for feature in reversed_features:

            self.decoders.append(
                DecoderBlock(
                    current_channels,
                    feature,
                    feature
                )
            )

            current_channels = feature

        self.output = nn.Conv2d(
            features[0],
            out_channels,
            kernel_size=1
        )

    def forward(self, x):

        skips = []

        for encoder in self.encoders:

            skip, x = encoder(x)

            skips.append(skip)

        x = self.bottleneck(x)

        for decoder, skip in zip(
            self.decoders,
            reversed(skips)
        ):

            x = decoder(
                x,
                skip
            )

        return self.output(x)


# TEST

if __name__ == "__main__":

    model = UNet()

    dummy = torch.randn(
        2,
        3,
        512,
        512
    )

    output = model(
        dummy
    )

    print(
        f"Input shape:  {dummy.shape}"
    )

    print(
        f"Output shape: {output.shape}"
    )

    assert output.shape == (
        2,
        1,
        512,
        512
    )

    parameters = sum(
        parameter.numel()
        for parameter in model.parameters()
        if parameter.requires_grad
    )

    print(
        f"Trainable parameters: "
        f"{parameters:,}"
    )

    print(
        "U-Net test passed."
    )