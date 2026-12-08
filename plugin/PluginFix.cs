using MediaBrowser.Common.Configuration;
using MediaBrowser.Common.Plugins;
using MediaBrowser.Model.Plugins;
using MediaBrowser.Model.Serialization;

namespace Jellyfin.SemanticDiscovery.Plugin;

// BasePlugin<T>'s constructor sets the assembly path and Version. The non-generic BasePlugin
// leaves Version null, and Jellyfin's plugin manager reads it right after creating the plugin.
public sealed class Plugin(IApplicationPaths paths, IXmlSerializer serializer)
    : BasePlugin<BasePluginConfiguration>(paths, serializer)
{
    public override string Name => "Semantic Discovery";

    public override string Description => "Semantic search and More Like This, backed by the semantic service.";

    public override Guid Id { get; } = Guid.Parse("de965148-5789-4e8c-9774-6d1409ef3478");
}
