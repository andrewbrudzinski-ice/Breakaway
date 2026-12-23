# House Call daily leaderboard: what hosting needs

The game page already has the leaderboard built in. It stays switched off until two values are filled in near the top of `index.html`:

```js
const LB={url:'',key:''};
```

`url` is a Supabase project URL and `key` is that project's public (anon) key. The anon key is meant to be public; the table rules below are what keep it safe.

## Why it can't run on the Claude page

The private Claude page can't talk to other servers, so scores can't be saved or loaded there. The leaderboard works once the game is hosted on its own site.

## What's needed (nothing here has been created yet)

1. **A GitHub repo for House Call (the repo is still named breakaway)** with these files: `index.html`, `data.json`, `manifest.json`, `icon.svg`, `sw.js`.
2. **A Supabase project** (the free tier is enough for a friends game). Run the SQL below once in its SQL editor.
3. **A Vercel project** linked to the repo. It's a static site, so there's no build step: Vercel just serves the files.
4. Put the Supabase URL and anon key into `LB` in `index.html` and push.
5. **Daily data:** the refresh job rebuilds `data.json` each morning. On hosting, that new `data.json` also needs to land in the repo (a commit from the refresh job, or a manual push).

## How it works for players

- After the day's drive, the end screen shows **Today's leaderboard** with a name box and a **Post my drive** button. The name is remembered on that phone.
- Each phone gets a random device id, so a phone can post once per day. Posting again does nothing.
- Ranking: touchdown (7) beats field goal (3) beats no score (0); ties go to fewer plays, then more yards, then whoever posted first.
- It shows the top 25 for the day and highlights your own row.

## Table and rules (run once in Supabase)

```sql
create table public.scores (
  id bigint generated always as identity primary key,
  day int not null check (day between 1 and 100000),
  name text not null check (char_length(name) between 1 and 20),
  device text not null check (char_length(device) between 1 and 64),
  points int not null check (points between 0 and 30),  -- a drive restarts after each score; 12 plays can hold at most four touchdowns (28)
  plays int not null check (plays between 1 and 14),
  yards int not null check (yards between -60 and 420),  -- total yards over the day's 12 plays
  deep int not null default 0 check (deep between 0 and 14),
  created_at timestamptz not null default now(),
  unique (day, device)
);
create index scores_day_rank on public.scores (day, points desc, yards desc, created_at);  -- the page orders by points, then yards, then who posted first

alter table public.scores enable row level security;
-- anyone can read the board
create policy "read scores" on public.scores for select using (true);
-- anyone can add one score per phone per day; nobody can edit or delete through the public key
-- only today's or yesterday's drive (Eastern; day 1 = Dec 21, 2026), so nobody posts scores for future days
create policy "add a score" on public.scores for insert with check (
  day between ((now() at time zone 'America/New_York')::date - date '2026-12-21') and ((now() at time zone 'America/New_York')::date - date '2026-12-21') + 1
);
```

## Honest limits

- Scores are trusted: someone who digs into the page could post a fake score. For a friends game that's usually fine. A later version could check drives on the server.
- Names aren't filtered for bad words. Deleting a row is easy from the Supabase dashboard.
- Supabase's free tier pauses a project after about a week with no traffic; the first visit after that wakes it up slowly.


## Drive ratings (Rate this drive)

The page keeps every rating on the phone. Once `LB` is filled in, it also sends the first rating per phone per day to this table. Ratings are write-only for the public key: players can't read each other's notes; you read them in the Supabase dashboard.

```sql
create table public.ratings (
  id bigint generated always as identity primary key,
  day int not null check (day between 1 and 100000),
  device text not null check (char_length(device) between 1 and 64),
  stars int not null check (stars between 1 and 5),
  tags text[] not null default '{}' check (cardinality(tags) <= 5),
  note text not null default '' check (char_length(note) <= 300),
  created_at timestamptz not null default now(),
  unique (day, device)
);
alter table public.ratings enable row level security;
-- anyone can add one rating per phone per day; nobody can read, edit or delete through the public key
create policy "add a rating" on public.ratings for insert with check (true);
```

A summary query for you: `select day, round(avg(stars),2) avg, count(*) n from ratings group by day order by day desc;`
