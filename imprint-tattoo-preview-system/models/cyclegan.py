"""Original optimized V2 generator, notebook cell 16."""
import torch.nn as nn

class Residual(nn.Module):
    def __init__(self,n):
        super().__init__(); self.conv_block=nn.Sequential(nn.ReflectionPad2d(1),nn.Conv2d(n,n,3,bias=True),nn.InstanceNorm2d(n),nn.ReLU(True),
            nn.ReflectionPad2d(1),nn.Conv2d(n,n,3,bias=True),nn.InstanceNorm2d(n))
    def forward(self,x): return x+self.conv_block(x)
class Generator(nn.Module):
    def __init__(self,ngf=64,blocks=9,upsampling="nearest_resize_conv"):
        if upsampling != "nearest_resize_conv": raise ValueError("V2 requires nearest_resize_conv")
        super().__init__(); layers=[nn.ReflectionPad2d(3),nn.Conv2d(3,ngf,7),nn.InstanceNorm2d(ngf),nn.ReLU(True)]
        n=ngf
        for _ in range(2): layers.extend([nn.Conv2d(n,n*2,3,2,1),nn.InstanceNorm2d(n*2),nn.ReLU(True)]); n*=2
        layers.extend(Residual(n) for _ in range(blocks))
        for _ in range(2): layers.extend([nn.Upsample(scale_factor=2,mode="nearest"),nn.ReflectionPad2d(1),nn.Conv2d(n,n//2,3,1),nn.InstanceNorm2d(n//2),nn.ReLU(True)]); n//=2
        layers.extend([nn.ReflectionPad2d(3),nn.Conv2d(n,3,7),nn.Tanh()]); self.model=nn.Sequential(*layers)
    def forward(self,x): return self.model(x)
