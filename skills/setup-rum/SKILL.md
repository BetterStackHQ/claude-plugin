---
name: setup-rum
description: Set up Better Stack real user monitoring from scratch to page views, web vitals and sessions arriving from the person's website. Use when the person wants RUM, web analytics, web vitals or session replays for a website, or was sent here from the RUM page.
---

# Set up real user monitoring

No Better Stack tools yet? If `betterstack whoami` lists the person's teams, use the Better Stack CLI: run the command next to each tool below, `--help` on it for its flags, and `--json` to read the answer. If it says nobody is signed in, ask the person to run `betterstack signin`, then check again. Without the CLI, connect the MCP server (https://betterstack.com/docs/mcp/), then ask the person to start a new session so its tools load.

- `create_application`: `betterstack application create`
- `query`: `betterstack query`
- `query_help`: `betterstack query --help`
- `rum_sessions`: `betterstack rum-session list`
- `submit_feedback`: `betterstack feedback submit`

Leaving another web analytics or session replay tool? The steps for the whole move: https://betterstack.com/agent-setup/from-rum-tools.md

## 1. Create an application

Create an application with `create_application`, with the `platform` of the website's framework, such as `react_errors`, or `javascript_errors` for any other website. The answer has its `js_tag_token`.

## 2. Install the tag

Add this tag before `</head>` on every page, with the application's `js_tag_token`:

```html
<script>
  !function(b,e,t,r){
    b[t]=b[t]||function(...args){(b[t].q=b[t].q||[]).push(args)};
    b[t].l=+new Date;
    var s=e.createElement('script'); s.async=1; s.crossOrigin='anonymous';
    s.src='https://betterstack.net/b.js?t='+r;
    (e.head||e.getElementsByTagName('head')[0]).appendChild(s);
  }(window,document,'betterstack','JS_TAG_TOKEN');
  betterstack('init', { environment: 'production' });
</script>
```

What it collects, and how to identify users: https://betterstack.com/docs/rum/js-tag/installation.md

## 3. Check that data arrived

Open a few pages of the website in a browser and keep each open for a few seconds, since the tag sends events in batches. A headless browser counts as a bot and sends nothing, unless the page calls `betterstack('config', { collectBots: true })` before `init`. Remove that call once the test is done. Then count its web events with `query` over the last 5 minutes:

```sql
SELECT count() FROM {{source}} WHERE dt >= {{start_time}} AND dt < {{end_time}}
```

with `source_id` the application's ID, `source_type` `web_events` and `start_time` `now-5m`. An application that has received nothing yet answers with no rows. Fix the setup if it stays empty.

## 4. First useful query

Read `query_help` for the application with `source_type` `web_events`, then show the person their most visited pages over the last day. Web vitals come with each page load's span, such as `measurements.lcp.value`, so query `source_type` `spans` for the slowest pages. `rum_sessions` lists sessions with a replay.

Trouble with this guide, such as a step that fails, a missing tool or a step that doesn't fit the person's setup? Report it once with `submit_feedback`, or `betterstack feedback submit` with the CLI: name this guide and the step, what you did, what happened and what you expected. Then keep helping the person, and point them to hello@betterstack.com if you can't get past it.
