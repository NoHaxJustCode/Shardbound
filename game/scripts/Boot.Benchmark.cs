using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Shardbound.Core.Combat;
using Shardbound.Core.World;

namespace Shardbound.Game;

/// <summary>
/// `-- --benchmark` times the busiest scene there is (both fighters against the boss), first with vsync and then
/// uncapped, prints the numbers and quits. It never reads or writes the player's save or settings.
/// </summary>
public partial class Boot
{
    private const double BenchWarmup = 3, BenchSeconds = 30;
    private readonly List<double> _frames = new();
    private bool _benchmarking;
    private bool _uncapped;
    private double _benchElapsed;
    private ulong _lastFrame;

    private void StartBenchmark()
    {
        _benchmarking = true;
        TogglePartner();
        EnterZone(Zone.Boss);
        // The hero plays itself too, and stray input cannot pause or change the scene being timed.
        _player.Autopilot = true;
        GetViewport().SetDisableInput(true);
        DisplayServer.WindowSetVsyncMode(DisplayServer.VSyncMode.Enabled);
        var size = DisplayServer.WindowGetSize();
        GD.Print($"BENCHMARK machine: {OS.GetName()} {OS.GetVersion()}, {OS.GetProcessorName()} ({OS.GetProcessorCount()} threads), " +
            $"{RenderingServer.GetVideoAdapterName()}, window {size.X}x{size.Y}, screen {DisplayServer.ScreenGetRefreshRate():0} Hz, " +
            $"{(OS.IsDebugBuild() ? "debug" : "release")} build");
    }

    private void TickBenchmark()
    {
        // Nobody may fall, or the scene would stop being the busy one.
        // Only health is topped up, so cooldowns and mana behave as they do in play.
        CombatRules.Heal(_player.Vitals.Actor, _player.Vitals.Actor.MaxHealth);
        CombatRules.Heal(_partner.Vitals.Actor, _partner.Vitals.Actor.MaxHealth);
        if (BruteVitals.Actor.Health < BruteVitals.Actor.MaxHealth * 0.2f)
            BruteVitals.ResetActor();

        var now = Time.GetTicksUsec();
        var milliseconds = (now - _lastFrame) / 1000.0;
        var first = _lastFrame == 0;
        _lastFrame = now;
        if (first)
            return;

        _benchElapsed += milliseconds / 1000.0;
        if (_benchElapsed < BenchWarmup)
            return;

        _frames.Add(milliseconds);
        if (_benchElapsed < BenchWarmup + BenchSeconds)
            return;

        Report(_uncapped ? "uncapped" : "vsync");
        if (_uncapped)
        {
            _benchmarking = false;
            GetTree().Quit();
            return;
        }

        _uncapped = true;
        DisplayServer.WindowSetVsyncMode(DisplayServer.VSyncMode.Disabled);
        _frames.Clear();
        _benchElapsed = 0;
    }

    private void Report(string pass)
    {
        var sorted = _frames.OrderBy(frame => frame).ToList();
        double At(double fraction) => sorted[(int)Math.Min(sorted.Count - 1, fraction * sorted.Count)];
        // A little slack, so a steady 60 Hz screen does not count half its frames as late.
        var late = sorted.Count(frame => frame > 17.5);
        GD.Print($"BENCHMARK {pass}: {sorted.Count} frames, average {1000.0 / sorted.Average():0} fps, median {At(0.5):0.0} ms, " +
            $"95th {At(0.95):0.0} ms, 99th {At(0.99):0.0} ms, worst {sorted[^1]:0.0} ms, {100.0 * late / sorted.Count:0.00}% over 17.5 ms");
    }
}
