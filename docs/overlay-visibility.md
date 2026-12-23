# Windows overlay visibility troubleshooting

## Incident (December 2026)

- The compact overlay disappeared on monitor 1 even while pressing or holding a key. Double-tapping Left Alt moved it to monitor 2, where it displayed normally.
- The disappearance was especially noticeable after frequently switching application windows, including Outlook.
- The terminal continued to report that the overlay was visible with nonzero opacity. Commit `28fc490` had added this status reporting.

Windows inspection established that the overlay had valid bounds on the primary display and the native `WS_EX_TOPMOST` style was set. Ordinary overlapping application windows nevertheless appeared above the overlay in the native stacking order. Reapplying `SetWindowPos` with `HWND_TOPMOST` restored its stacking position without changing the foreground window. The reason Windows originally reordered the window has not been established.

## Recovery implemented

`src/corne_live/ui/windows.py` applies `SetWindowPos` with `SWP_NOMOVE`, `SWP_NOSIZE` and `SWP_NOACTIVATE`. The overlay keeps its existing window handle, position, size and click-through behavior. `src/corne_live/ui/preview.py` calls this operation at startup, when typing resumes, when changing monitors, when the foreground window changes (checked every 250 ms), and every five seconds while the overlay is shown with nonzero opacity. The foreground window handle is used transiently for comparison and is never logged.

The status line now reports `shown by Qt` for a shown window with nonzero opacity. This is the Qt window state. Windows stacking and compositing determine whether its contents actually appear on the desktop.

## If the problem returns

1. Restart Corne Live to ensure the current code is loaded and enable diagnostic messages with `--stdout true` (at launch or in the running terminal). Confirm whether a held key restores the overlay, whether the terminal reports nonzero opacity, and whether double-tapping the monitor shortcut moves it to a working display.
2. Use `uv run main.py --fade-after 0` with the usual configuration to disable automatic fading for the duration of one run. If the symptom persists with nonzero opacity, investigate placement and stacking.
3. Close the live instance and check display numbering with `uv run main.py --list-monitors`. Qt's display numbers can differ from Windows Settings.
4. Use the synthetic preview to test rendering independently of the receiver. Repeat this command for each affected monitor, switching between normal application windows while the preview is displayed.

   ```sh
   uv run main.py --no-config --mode preview --monitor 1 --size 85 --opacity 0.75 --position bottom-center
   ```

5. If the overlay is still missing, inspect the native window while the symptom is occurring. The following PowerShell script reports its bounds, topmost style, and number of visible ordinary windows above it. Run it in native Windows PowerShell as the normal user with exactly one compact Corne Live instance open. It does not log other window titles or typed text.

   ```powershell
   Add-Type @"
   using System;
   using System.Runtime.InteropServices;
   public class OverlayStackProbe {
       [StructLayout(LayoutKind.Sequential)]
       public struct RECT { public int Left, Top, Right, Bottom; }
       [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
       [DllImport("user32.dll")] public static extern IntPtr GetWindow(IntPtr h, uint command);
       [DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int index);
       [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
       [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
   }
   "@
   [OverlayStackProbe]::SetProcessDPIAware() | Out-Null
   $overlays = @(Get-Process | Where-Object { $_.MainWindowTitle -like 'Corne Live*Preview*' })
   if ($overlays.Count -ne 1) { throw 'Expected exactly one Corne Live window' }
   $handle = $overlays[0].MainWindowHandle
   $bounds = New-Object OverlayStackProbe+RECT
   [OverlayStackProbe]::GetWindowRect($handle, [ref]$bounds) | Out-Null
   $topmost = ([OverlayStackProbe]::GetWindowLong($handle, -20) -band 8) -ne 0
   $above = 0
   $window = [OverlayStackProbe]::GetWindow($handle, 3)
   while ($window -ne [IntPtr]::Zero) {
       if ([OverlayStackProbe]::IsWindowVisible($window) -and
           (([OverlayStackProbe]::GetWindowLong($window, -20) -band 8) -eq 0)) {
           $above++
       }
       $window = [OverlayStackProbe]::GetWindow($window, 3)
   }
   $bounds
   "Topmost style: $topmost"
   "Visible ordinary windows above overlay: $above"
   ```

   Bounds on a secondary display may include negative coordinates. Compare the overlay rectangle with the intended display's desktop bounds. A correct rectangle, a set topmost style and ordinary windows above the overlay reproduce the stacking anomaly observed in this incident. The count includes windows anywhere on the desktop, so check whether their bounds overlap the overlay when investigating actual occlusion.

6. Check that restoring the native topmost position changes the stacking order while preserving the user's foreground window. Inspect the `restore_topmost` implementation and use the existing `restore_overlay_topmost` call path for changes. Avoid recreating the native window during recovery because Raw Input can be registered to its existing handle.

## Verification

The synthetic preview was rendered on both connected Windows displays, including after idle fades. Native tests deliberately demoted the synthetic overlay and restored it on each display. A further test simulated twelve foreground-window changes while alternating displays. Each restoration preserved the foreground window, click-through style and native window handle. The existing 32 automated tests also passed.

The original live receiver and Outlook workflow still require owner confirmation after restarting with the updated code. If the incident recurs, record the capture mode, Qt status, opacity, target monitor, native bounds, stacking-order result and the application-switching sequence. Use sanitized diagnostic results for public issue reports.
