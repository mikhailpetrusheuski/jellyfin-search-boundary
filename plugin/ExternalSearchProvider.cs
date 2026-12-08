using System.Runtime.CompilerServices;
using MediaBrowser.Controller.Library;
using MediaBrowser.Model.Configuration;

namespace Jellyfin.SemanticDiscovery.Plugin;

/// <summary>The same search as an external provider, with no permission check of its own.</summary>
public sealed class SemanticSearchProvider(SemanticServiceClient service) : IExternalSearchProvider
{
    public string Name => "Semantic Discovery";

    public MetadataPluginType Type => MetadataPluginType.SearchProvider;

    public int Priority => 50;

    public bool CanSearch(SearchProviderQuery query) => !string.IsNullOrWhiteSpace(query.SearchTerm);

    public async IAsyncEnumerable<SearchResult> SearchAsync(
        SearchProviderQuery query, [EnumeratorCancellation] CancellationToken cancellationToken)
    {
        var hits = await service.SearchAsync(query.SearchTerm, Math.Clamp(query.Limit ?? 20, 1, 100), cancellationToken);
        foreach (var hit in hits)
        {
            yield return new SearchResult(hit.Id, (float)Math.Min(hit.Score * 100, 99));
        }
    }

    // ISearchProvider's Task-returning overload; Jellyfin calls the streaming one for external providers.
    async Task<IReadOnlyList<SearchResult>> ISearchProvider.SearchAsync(
        SearchProviderQuery query, CancellationToken cancellationToken)
    {
        var results = new List<SearchResult>();
        await foreach (var result in SearchAsync(query, cancellationToken))
        {
            results.Add(result);
        }

        return results;
    }
}
