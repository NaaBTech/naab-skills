# Networking and TLS Reference

Read this for connectivity testing, DNS, firewalls, proxies, load balancers, SSH, and TLS certificates.

## Troubleshooting Order

Check layers from lowest to highest to avoid wasted effort:

1. **Link and address:** interface up, IP reachable, route correct.
2. **DNS:** name resolves to the expected address from the right resolver.
3. **Port and firewall:** target port open from the client source, allowed by firewall or security group.
4. **TLS:** handshake succeeds, chain valid, hostname matches, protocol supported.
5. **Proxy or load balancer:** backend health, timeouts, forwarded headers, routing rules.
6. **Application:** process listening, health endpoint, logs, dependencies.
7. **Resources:** CPU, memory, disk, connections, file descriptors.

For each step, use one probe and confirm the result before moving on.

## DNS

- Record types: A and AAAA for addresses, CNAME for aliases, MX for mail, TXT for verification and policy records.
- Use TTLs that balance caching and change speed. Lower TTL before planned cutovers.
- Verify changes from both authoritative and recursive resolvers and from more than one network.
- Check CAA and DNSSEC settings when they apply.
- Common failures: wrong zone, missing trailing dot, stale cached record, wrong record type, split-horizon mismatch.

## Firewalls and Security Groups

- Default deny inbound. Add specific allow rules for port and source. Restrict management interfaces.
- Check both the host firewall and any network firewall or cloud security group; a blocked flow may fail at either.
- Stateful firewalls track return traffic automatically; stateless ACLs require explicit ephemeral return-port rules for outbound connections.
- Log denied traffic when debugging. Remove temporary broad rules after the fix.

## Proxies and Load Balancers

- Forward appropriate headers and trust them only from the proxy.
- Configure bounded timeouts: longer than the expected backend response time but with an explicit upper limit, so a slow backend fails fast instead of holding connections indefinitely. Use health checks that reflect real readiness.
- Set correct source IP handling for logs and rate limits.
- Use TLS termination at the edge with valid certificates and secure backend connections where required.
- Common 502/503/504 causes: backend down, wrong port or address, health check path failing, timeout too short, TLS mismatch, connection limits reached.

## SSH

- Use key-based authentication with modern key types. Protect private keys on disk.
- Set client keepalive and server idle timeout where needed.
- Use host key verification. Do not disable it to bypass warnings.
- Use jump hosts or proxies for private networks and log access.
- Keep agent forwarding disabled unless needed.

## TLS Certificates

### Issue and renew

- Automate certificate issuance and renewal (for example ACME for public sites, an internal certificate authority for private services).
- Renew well before expiry. Alert on both expiry and renewal failure.
- Use DNS-01 or HTTP-01 challenges as appropriate; protect challenge credentials.

### Validate

- Check the presented chain and intermediate certificates.
- Confirm hostname match, including wildcard scope (a wildcard covers one label only).
- Confirm protocol version (TLS 1.2 or 1.3; disable obsolete TLS 1.0/1.1) and cipher support for expected clients.
- Protect TLS private keys with restrictive permissions or a managed key store.
- Check the expiry date and any revocation mechanism in use.

### Common failures

- Expired certificate or incomplete chain.
- Name mismatch (wrong subdomain or SAN missing).
- Protocol or cipher not supported by the client.
- Private key mismatch with the certificate.
- Renewal job failed silently.

## Handy Diagnostic Approach

For any connection failure, capture:

1. The exact failing name, address, port, and client source.
2. Whether DNS resolves and to which address.
3. Whether the TCP connection is accepted.
4. The TLS result, if applicable.
5. The server-side logs at the same timestamp.
6. The firewall or security group decision for that flow.

Record the results of each check in the incident or change record so the cause is visible.

## Verification

- Run syntax/config validation before reloading proxies, firewalls, or DNS zones.
- Confirm DNS record values and TTLs from both authoritative and public resolvers.
- Test both allowed and blocked network flows from representative client sources.
- Verify TLS chain, hostname match, protocol version, expiry date, and renewal dry-run status.
