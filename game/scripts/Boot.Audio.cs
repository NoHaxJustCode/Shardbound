namespace Shardbound.Game;

/// <summary>Sound settings. Everything else about sound is in <see cref="AudioDirector"/>.</summary>
public partial class Boot
{
    /// <summary>For test scripts, which cannot reach the settings object.</summary>
    public void SetVolumes(float music, float sfx)
    {
        Settings.MusicVolume = music;
        Settings.SfxVolume = sfx;
    }
}
