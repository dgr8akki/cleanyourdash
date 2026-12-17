# Security

## Reporting a problem privately

If you find a security problem, report it privately: open the repository's **Security**
tab and choose **Report a vulnerability**. Please do not open a public issue for it.

You will get an answer within a few days. Once a fix is out, the report can be published
with credit to you, if you want it.

## What counts

- The tool sending a command to a unit that it should not: anything other than reading,
  `pm disable-user --user 0` and `pm enable --user 0`.
- A way to make the tool get round its safety rules, for example through a crafted unit
  list or record.
- `report`, a record or a backup leaking an identifier into something meant to be shared.
- Anything in the repository that could harm a car or its owner if followed.

A car function that stopped working after a session is a safety problem, but not a secret
one: use the "A protected function broke" issue form so others can see it quickly.

## Debugging is a door

Network debugging lets anyone on the same network who is accepted by the unit control it.
That is why every session ends with debugging switched off and
`python3 tools/dash.py closed <unit address>` proving the port is closed.
