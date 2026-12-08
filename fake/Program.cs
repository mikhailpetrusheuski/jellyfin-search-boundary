// Stands in for the semantic service: same GET /search shape, with rankings and faults set by the evaluation.
var app = WebApplication.CreateBuilder(args).Build();
var rankings = new Dictionary<string, Hit[]>();
var mode = "healthy";

app.MapPut("/ranking", (Dictionary<string, Hit[]> body) =>
{
    rankings = body;
    return Results.Ok();
});

app.MapPut("/mode/{value}", (string value) =>
{
    mode = value;
    return Results.Ok();
});

app.MapGet("/search", async (string q, int limit, CancellationToken cancellationToken) =>
{
    app.Logger.LogWarning("search q={Query} limit={Limit} mode={Mode}", q, limit, mode);
    if (mode == "error")
    {
        return Results.StatusCode(500);
    }

    if (mode == "hang")
    {
        await Task.Delay(Timeout.Infinite, cancellationToken);
    }

    var ranking = rankings.GetValueOrDefault(q) ?? rankings.GetValueOrDefault("mixed") ?? [];
    return Results.Ok(ranking.Take(limit));
});

app.Run();

internal sealed record Hit(Guid Id, double Score);
