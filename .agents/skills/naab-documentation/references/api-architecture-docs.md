# API and Architecture Documentation Reference

Read this when documenting an API, public interface, or system architecture.

## API Documentation

### Coverage

For each endpoint or public function:

- Purpose in one sentence.
- Method, path, or signature.
- Authentication and required permissions.
- Request parameters: name, type, required, default, constraints, location (path, query, header, body).
- Response: status codes and body shape.
- Errors: error codes, meaning, typical cause, and fix.
- Rate limits, timeouts, pagination, idempotency, and versioning notes.

### Example format

````markdown
## Create a Project

`POST /v1/projects`

Creates a project for the authenticated user. Requires header `Authorization: Bearer YOUR_API_KEY`.

### Request
| Field | Type | Required | Notes |
|---|---|---|---|
| name | string | yes | 1–100 characters, unique per account |
| region | string | no | Defaults to `eu-west-1` |

### Response `201 Created`
```json
{ "id": "proj_123", "name": "Website", "region": "eu-west-1" }
```

### Error example `409 Conflict`
```json
{ "error": { "code": "name_taken", "message": "A project with this name already exists." } }
```

### Errors
| Status | Code | Meaning |
|---|---|---|
| 400 | invalid_name | Missing or invalid name |
| 401 | unauthorized | Missing or invalid credentials |
| 409 | name_taken | Name already exists in the account |
````

Use realistic placeholders such as `YOUR_API_KEY`, never real credentials.

### Guidance for each example

- Use one complete example per main use case, showing request and response.
- Keep examples consistent with the current version.
- Document defaults explicitly ("if omitted, ...").
- Explain pagination parameters and sorting behavior.
- Show error examples for common failures, not only success.

### Generation and drift

When API definitions are generated from a schema, treat the schema as the source and the generated page as output. Add a short human-written overview and use-case examples. Check that generated docs match the current version.

## Architecture Documentation

### Recommended sections

1. **Purpose and scope:** what the system does, users, and current boundaries.
2. **Context:** external systems, dependencies, and constraints.
3. **Components:** each module or service with responsibility and owner. A simple list or table works.
4. **Interfaces and data flow:** how components communicate, what data moves, where trust boundaries are.
5. **Data:** stores, ownership, schema overview, retention, and sensitive data handling.
6. **Deployment:** environments, runtime, scaling, configuration, and rollout.
7. **Reliability:** failure modes, retries, backups, recovery targets, monitoring.
8. **Security:** authentication, authorization, secrets, and key controls.
9. **Decisions:** links to ADRs and open questions.
10. **Limitations and technical debt.**

### Diagram guidance

- Keep diagrams simple and label arrows with what flows (request, event, data).
- Include a text description beside or instead of diagrams so it stays accessible and searchable.
- Show external systems and trust boundaries.
- Keep one diagram for overview and separate focused diagrams for complex flows.

### Writing for developers

- Explain boundaries and constraints first; readers can then read code for details.
- Describe ownership and invariants: what each component guarantees to others.
- Record what is intentionally not done and why, so future readers do not "fix" it.

## Review Checklist

- [ ] All public endpoints or interfaces documented with real parameters and types
- [ ] Auth, permissions, errors, limits, and pagination included
- [ ] Examples complete, current, and free of real secrets
- [ ] Architecture shows components, boundaries, data flow, and deployment
- [ ] Decisions and limitations recorded
- [ ] Links between architecture docs, ADRs, and API docs work
- [ ] Examples verified against the API/schema, or labeled untested
- [ ] Version or date shown for volatile details
