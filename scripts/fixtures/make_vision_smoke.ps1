# Generates the synthetic 1280x720 screenshot used by scripts/vision_smoke.py.
# Usage: pwsh -File scripts/fixtures/make_vision_smoke.ps1 [-OutPath <png>]
param([string]$OutPath = (Join-Path $PSScriptRoot "vision-smoke.png"))

Add-Type -AssemblyName System.Drawing

$W = 1280; $H = 720
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

function Color([string]$hex) { return [System.Drawing.ColorTranslator]::FromHtml($hex) }
function Brush([string]$hex) { return New-Object System.Drawing.SolidBrush((Color $hex)) }
function Fill([string]$hex, [int]$x, [int]$y, [int]$w, [int]$h) { $g.FillRectangle((Brush $hex), $x, $y, $w, $h) }
function Border([string]$hex, [int]$x, [int]$y, [int]$w, [int]$h, [int]$thick = 2) {
  $p = New-Object System.Drawing.Pen((Color $hex), $thick)
  $g.DrawRectangle($p, $x, $y, $w, $h); $p.Dispose()
}
function Text([string]$text, [int]$x, [int]$y, [int]$size, [string]$hex, [bool]$bold = $false) {
  $style = if ($bold) { [System.Drawing.FontStyle]::Bold } else { [System.Drawing.FontStyle]::Regular }
  $font = New-Object System.Drawing.Font("Arial", $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
  $g.DrawString($text, $font, (Brush $hex), [float]$x, [float]$y)
  $font.Dispose()
}
function TextCentered([string]$text, [int]$x, [int]$y, [int]$w, [int]$h, [int]$size, [string]$hex, [bool]$bold = $false) {
  $style = if ($bold) { [System.Drawing.FontStyle]::Bold } else { [System.Drawing.FontStyle]::Regular }
  $font = New-Object System.Drawing.Font("Arial", $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
  $sf = New-Object System.Drawing.StringFormat
  $sf.Alignment = [System.Drawing.StringAlignment]::Center
  $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
  $rect = New-Object System.Drawing.RectangleF([float]$x, [float]$y, [float]$w, [float]$h)
  $g.DrawString($text, $font, (Brush $hex), $rect, $sf)
  $font.Dispose()
}

# Background and chrome
Fill "#202124" 0 0 $W $H
Fill "#2b2d31" 0 0 $W 64
Fill "#26282c" 0 64 260 ($H - 64)
Text "Acme Dashboard" 28 19 22 "#f1f3f4" $true

# Sidebar
Text "Home" 40 100 17 "#f1f3f4"
Text "Files" 40 155 17 "#f1f3f4"
Text "Search" 40 210 17 "#f1f3f4"
Fill "#1a73e8" 16 264 228 44
Text "Settings" 40 273 17 "#ffffff" $true

# Main content
Text "Account settings" 320 88 30 "#ffffff" $true
Text "Manage your profile and preferences." 320 136 16 "#9aa0a6"
Text "Display name" 320 204 15 "#9aa0a6"
Fill "#303134" 320 232 440 50
Border "#5f6368" 320 232 440 50 2
Text "Wakim" 338 246 18 "#f1f3f4"

# Checkbox 1: checked (blue box with white tick)
Fill "#1a73e8" 320 320 26 26
$tick = New-Object System.Drawing.Pen([System.Drawing.Color]::White, 3)
[System.Drawing.Point[]]$tickPoints = @(
  (New-Object System.Drawing.Point(326, 333)),
  (New-Object System.Drawing.Point(331, 339)),
  (New-Object System.Drawing.Point(341, 327))
)
$g.DrawLines($tick, $tickPoints)
$tick.Dispose()
Text "Email notifications" 362 322 18 "#f1f3f4"

# Checkbox 2: unchecked
Border "#9aa0a6" 320 372 26 26 2
Text "Weekly digest" 362 374 18 "#f1f3f4"

# Bottom-right action buttons
Fill "#3c4043" 720 620 140 56
TextCentered "Cancel" 720 620 140 56 17 "#ffffff" $false
Fill "#1a73e8" 880 620 210 56
TextCentered "Save changes" 880 620 210 56 17 "#ffffff" $true
Fill "#d93025" 1110 620 150 56
TextCentered "Delete account" 1110 620 150 56 17 "#ffffff" $true

$bmp.Save($OutPath, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output "saved $OutPath"
