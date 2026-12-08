FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
COPY Fake.csproj Program.cs /src/
RUN dotnet publish /src/Fake.csproj -c Release -o /app --nologo -v q

FROM mcr.microsoft.com/dotnet/aspnet:10.0
COPY --from=build /app /app
WORKDIR /app
ENTRYPOINT ["dotnet", "Fake.dll"]
