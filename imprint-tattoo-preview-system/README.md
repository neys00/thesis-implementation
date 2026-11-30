# IMPRINT. Tattoo preview Studio

On Windows, run `./setup.ps1` in PowerShell, then `./run.ps1`. Open the local address printed by Streamlit.

In VS Code, open this directory and use **Terminal → New Terminal** for those commands. Select `.venv/Scripts/python.exe` as the Python interpreter after setup. The source archive excludes model weights.

Upload a body photo and a tattoo design. Choose the body part, then position the tattoo with the canvas and the Adjust controls inside the placement studio. Select **Confirm placement** to lock the draft. Choose **Edit placement** to revise it or **Generate preview** to render it. Compare the output with the original photo and select **Download PNG** to export at the photo’s resolution.

The local rendering pipeline extracts the artwork, applies the thesis thin-plate spline warp, and composites the tattoo onto the photograph. CycleGAN refinement requires the compatible generator at `weights/G_A_TPS_to_real.pth`. When that checkpoint is unavailable, the Studio offers the TPS composite. See [implementation provenance](reports/implementation_provenance.md) for the model and notebook sources.

### Studio design and behavior

The intro runs once per browser-tab session. Reduced-motion users go straight to the workspace. Use the sun and moon beside Help to choose the appearance. The center Browse button and the body-photo dropzone share a file input.

Compared with the supplied artwork, body-region chips start unselected so a back or leg photo cannot silently inherit an arm placement. Adjustments unlock as soon as both images are available. Generation reports real pipeline activity in Results. Downloads use PNG, the format produced by the full-resolution exporter.

[Desktop reference comparison](reports/studio-comparison.png) · [Tablet](reports/studio-768.png) · [Phone](reports/studio-390.png)
