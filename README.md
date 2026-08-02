# reddit-reader

A personal, read-only Reddit client. Given a link to one post, it fetches that
post and its comments through the Reddit Data API and prints them as markdown.

That is the entire program — one file, ~180 lines, Python standard library only.

## Why it exists

I am a Korean speaker, and most of the technical threads I follow are in
English. When I come across a Reddit link I want to read it in my own language,
so I paste it to a personal AI assistant running on my own machine, which uses
this client to fetch the post and then summarizes and translates it for me.

The AI-assisted nature of this client is stated up front, per the transparency
requirement of Reddit's [Responsible Builder Policy][rbp].

[rbp]: https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy

## Scope

**What it does**

- One post per invocation, triggered by hand, from a link I already have
- `GET /comments/{id}` only — the post and its comment tree
- Sends a descriptive `User-Agent` naming the client, the platform, and my
  Reddit username
- Prints to stdout and exits

**What it does not do**

- No write scopes. It cannot post, comment, vote, message, or moderate — the
  token is app-only (`client_credentials`) and no write endpoint is called.
- No crawling. It does not browse subreddits, follow links, or enumerate
  listings. It fetches the single post it was given.
- No storage. Nothing is written to disk, cached, archived, or redistributed.
- No model training. Fetched content is read in the moment and discarded.
- No profiling. No inference of sensitive characteristics, no attempt to
  re-identify or de-anonymize anyone.

Expected volume: well under 10 requests per day, one user, one account.

## Why not Devvit

Devvit apps live on Reddit — installed to a subreddit, rendered inside Reddit's
UI, driven by Reddit-side events. This runs in the opposite direction: an
external client on my own machine that reads one post on demand and shows it to
me outside Reddit, in my own chat client. It installs to no subreddit and
renders no surface on Reddit, so there is no Devvit surface it maps onto.

## Usage

```bash
export REDDIT_CLIENT_ID=...
export REDDIT_CLIENT_SECRET=...
export REDDIT_USERNAME=your_reddit_username   # used in the User-Agent

./reddit_reader.py https://www.reddit.com/r/ClaudeAI/comments/abc123/some_title/
./reddit_reader.py abc123 --limit 30
```

Share links (`/r/<sub>/s/<code>`) are not handled — open one in a browser and
pass the `/comments/...` permalink it lands on.

## Status

Pending Data API access approval. The client is written against the documented
API but has not been run against it, since app registration now requires
approval first.

## License

MIT
