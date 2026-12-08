# Jellyfin search boundary

What a restricted Jellyfin user actually gets when a plugin adds semantic search, measured on a real server.

Read the write-up: [Microsoft's Jellyfin Search Sample Passed My Permission Test. Then I Restarted the Server](https://medium.com/@mikhail.petrusheuski/microsofts-jellyfin-search-sample-passed-my-permission-test-then-i-restarted-the-server-3ca5635239cc).

The plugin under test is the search provider from
[jellyfin-semantic-discovery](https://github.com/luisquintanilla/jellyfin-semantic-discovery) (MIT),
built from commit `ebf7083`. The semantic service is replaced by a small stub whose rankings and faults the test
controls, so no models or vector database are needed.

## Run

Needs only Docker.

```bash
./run.sh                                          # Jellyfin 12.4, all variants
JELLYFIN_TAG=12.0.20260908-012347 ./run.sh sample pluginfix
```

Each variant starts a fresh server with a 5-film library, a 120-film private library and a user who may open only
the first. Nothing is published on a host port.

## Variants

| Variant | Change to the sample |
| --- | --- |
| `sample` | none |
| `nocheck` | the user argument removed from `GetItemById` |
| `external` | an `IExternalSearchProvider` with no permission check of its own |
| `bounded` | a 2 second deadline on the search call |
| `pluginfix` | plugin class derives from `BasePlugin<BasePluginConfiguration>` |

## Results

Restricted user, same outcome in 3 of 3 runs through `/Items` and `/Search/Hints`:

| Variant, ranking | Private films | Own results |
| --- | --- | --- |
| sample, mixed | 0 | 3 |
| nocheck, mixed | 3 | 3 |
| external, mixed | 0 | 3 |
| sample, 120 private films ranked first | 0 | 0 |

| Stub behaviour | Keyword search |
| --- | --- |
| HTTP 500 | still answers |
| never answers, `sample` | no reply in 20 s |
| never answers, `bounded` | answers in 2 s |

After one server restart only `pluginfix` still registers the semantic provider. The others are marked
Malfunctioned on first start (`NullReferenceException` in `PluginManager.CreatePluginInstance`) and skipped.

## Limits

The rankings are arranged to probe the boundary. This says nothing about how often a real embedding model would
crowd out a user's own items, or about search quality.

## License

GPL-2.0, the license of the Jellyfin libraries the plugin compiles against.
