# Shop

A small shop, to try the development server on. One SQL Server database and four programs:

| Folder | What it is |
| --- | --- |
| `db/` | `migrations/` creates the database, `seed.sql` fills it with made-up data |
| `api/` | C# web API over the database: products, and orders |
| `web/` | React and TypeScript site that lists the products |
| `mobile/` | Flutter app that lists the products |
| `report/` | Python report of sales by product |

`check` builds and tests everything; `check api` only that folder. `db reset` makes the database
again from `db/`. `serve start api --port 5000 -- dotnet run --project api/Shop.Api --urls http://127.0.0.1:5000`
runs the API.
