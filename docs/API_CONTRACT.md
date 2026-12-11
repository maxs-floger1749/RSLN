# RSLN Web API contract (draft)

This document defines transport contracts only. It does **not** claim that the current web client has a backend, account system, or end-to-end encryption.

## Design constraints

- The service transports opaque encrypted envelopes; it must never receive plaintext message bodies or private identity keys.
- Device identity and key lifecycle must be implemented with a reviewed E2EE library/protocol. This repository does not implement cryptographic primitives.
- All identifiers are opaque, server-generated strings. Timestamps are UTC RFC 3339.
- Every request is authenticated and bound to an account and device. Authorization is checked server-side for every conversation operation.
- Payload sizes, attachment sizes, request rates, and retention are bounded. Reject unknown schema versions and oversized inputs.

## Resource shapes

### Account
```json
{ "id": "acct_opaque", "createdAt": "2026-01-01T00:00:00Z", "status": "active" }
```

### Device
```json
{ "id": "dev_opaque", "accountId": "acct_opaque", "label": "Browser", "createdAt": "2026-01-01T00:00:00Z", "revokedAt": null, "identityKeyRef": "protocol-managed-reference" }
```
Private keys never appear in API responses. Public identity/key material is protocol-specific and must be versioned separately from this transport contract.

### Conversation
```json
{ "id": "conv_opaque", "kind": "direct", "memberDeviceIds": ["dev_a", "dev_b"], "createdAt": "2026-01-01T00:00:00Z" }
```

### Encrypted envelope
```json
{ "id": "msg_opaque", "conversationId": "conv_opaque", "senderDeviceId": "dev_opaque", "protocol": "unselected", "protocolVersion": 1, "ciphertext": "base64url", "createdAt": "2026-01-01T00:00:00Z", "expiresAt": null }
```

## Endpoint outline

| Method | Path | Purpose |
|---|---|---|
| POST | `/v1/accounts` | Create account; abuse controls and verification required |
| GET | `/v1/devices` | List caller's active devices |
| POST | `/v1/devices` | Register a device after protocol-level key setup |
| DELETE | `/v1/devices/{deviceId}` | Revoke a device and invalidate its sessions |
| GET | `/v1/conversations` | List conversations visible to caller |
| POST | `/v1/conversations` | Create direct or group conversation |
| GET | `/v1/conversations/{id}/messages` | Fetch encrypted envelopes using cursor pagination |
| POST | `/v1/conversations/{id}/messages` | Submit encrypted envelope; server validates membership and quotas |

## Envelope acceptance rules

1. Require authenticated sender device and active membership.
2. Enforce schema version, ciphertext encoding, maximum byte size, and idempotency key.
3. Reject senderDeviceId values not bound to the authenticated session.
4. Persist ciphertext and routing metadata only; never log request bodies or authorization headers.
5. Apply retention and deletion policy consistently; document metadata retained by the service.
6. Delivery acknowledgements are not proof of recipient decryption or message authenticity.

## Open decisions before implementation

- Select a maintained, audited browser-compatible E2EE implementation after licence, threat-model, multi-device, and recovery review.
- Decide account recovery and device linking without server-side escrow of private keys.
- Define group membership changes, key rotation, attachment encryption, push notification metadata, and abuse reporting.
- Specify rate limits, pagination ceilings, retention, deletion, and backup semantics.

**Status:** architecture draft; no API server or cryptographic protocol is implemented by this contract.

### Server-side envelope context requirements
The envelope validator must receive a server-authorized context containing the authenticated device ID, the authorized conversation ID, and the unique active member-device ID list. The request path/body conversation ID must match that authorized conversation ID; clients must not supply or override this authorization context. Expiry, when present, must be later than creation. Timestamps must be real UTC calendar timestamps, not merely strings accepted by permissive date parsers.
