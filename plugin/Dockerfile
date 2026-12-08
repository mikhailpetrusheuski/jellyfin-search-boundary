# Builds variants of Microsoft's sample search plugin (MIT), pinned to one commit.
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
ARG SAMPLE_COMMIT=ebf708311952a5fa7b7f539c5db2ec440117a6b7
RUN git clone -q https://github.com/luisquintanilla/jellyfin-semantic-discovery /sample \
 && git -C /sample checkout -q $SAMPLE_COMMIT
COPY Probe.csproj ExternalSearchProvider.cs PluginFix.cs /work/
RUN set -eu; src=/sample/src/Jellyfin.SemanticDiscovery.Plugin; \
    for v in sample nocheck external bounded pluginfix; do \
      d=/variants/$v; mkdir -p $d; \
      cp /work/Probe.csproj $src/Plugin.cs $src/SemanticServiceClient.cs $src/ServiceRegistrator.cs $d/; \
      if [ $v = external ]; then cp /work/ExternalSearchProvider.cs $d/; else cp $src/SemanticSearchProvider.cs $d/; fi; \
    done; \
    sed -i 's/GetItemById<BaseItem>(id, user)/GetItemById<BaseItem>(id)/' /variants/nocheck/SemanticSearchProvider.cs; \
    sed -i 's/IReadOnlyList<SearchHit> hits = await service.SearchAsync(\(.*\), cancellationToken);/using var budget = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);\n        budget.CancelAfter(TimeSpan.FromSeconds(2));\n        IReadOnlyList<SearchHit> hits = await service.SearchAsync(\1, budget.Token);/' /variants/bounded/SemanticSearchProvider.cs; \
    cp /work/PluginFix.cs /variants/pluginfix/Plugin.cs; \
    ! grep -q 'GetItemById<BaseItem>(id, user)' /variants/nocheck/SemanticSearchProvider.cs; \
    grep -q 'budget.Token' /variants/bounded/SemanticSearchProvider.cs; \
    for v in sample nocheck external bounded pluginfix; do \
      dotnet publish /variants/$v/Probe.csproj -c Release -o /out/$v --nologo -v q; \
      cp /sample/src/Jellyfin.SemanticDiscovery.Plugin/meta.json /out/$v/; \
    done

FROM alpine:3
COPY --from=build /out /out
