# E2EE implementation review — browser client

Review date: 2026-12-09. This is a source and platform review, not a cryptographic audit or protocol selection.

## Executive result

**Do not ship an E2EE claim or add cryptographic code to the current HTML mock.** Neither candidate is ready to drop directly into the current browser-only client without a dedicated integration and security review.

## Candidate A — Signal libsignal

Official source: https://github.com/signalapp/libsignal

- Implements Signal Protocol primitives and the Double Ratchet; the repository exposes Java, Swift and TypeScript interfaces backed by Rust.
- The published TypeScript package is intended for Signal's own clients. The upstream README explicitly says use outside Signal is unsupported and APIs/implementations may change.
- The Node distribution contains native platform binaries. The official README's build/test workflow is Node/pnpm and does not document a supported browser/WebAssembly build for the web client.
- License is AGPL-3.0 (verify the exact package/release license and obligations with counsel before distribution).
- This is the closest candidate for 1:1 Signal-style sessions, but browser compatibility, redistribution, API stability, multi-device lifecycle and integration boundaries remain blockers.

Sources:
- https://github.com/signalapp/libsignal
- https://www.npmjs.com/package/@signalapp/libsignal-client
- https://github.com/signalapp/libsignal/releases

## Candidate B — OpenMLS

Official source: https://github.com/openmls/openmls

- Implements the IETF Messaging Layer Security protocol (RFC 9420), intended for secure groups.
- OpenMLS documents WebAssembly compilation. The WASM build requires JavaScript APIs for secure randomness and current time; the js feature enables those dependencies.
- Its README distinguishes supported and CI-built-but-unsupported targets. WASM support must therefore be validated against the exact release, browser targets and test coverage rather than inferred from a successful compile.
- The repository's license is MIT. Confirm the selected release and transitive crypto-provider licenses before bundling.
- OpenMLS is a credible MLS research/PoC candidate, not an already integrated browser SDK. Persistence, credential lifecycle, key packages, group state, storage encryption, recovery, worker isolation and interoperability still need design and tests.

Sources:
- https://openmls.tech/
- https://book.openmls.tech/user_manual/wasm.html
- https://github.com/openmls/openmls
- https://github.com/openmls/openmls/blob/main/LICENSE
- https://www.rfc-editor.org/rfc/rfc9420

## Protocol and platform implications

- Signal Protocol and MLS solve related but different messaging problems. Do not combine them in a single conversation without an explicit cross-protocol identity and UX design.
- RFC 9420 is the normative MLS specification; an implementation's existence does not prove interoperability or correct deployment.
- A browser-only static page has no safe place to persist private session state by default. The storage design must address XSS, device compromise, backup and revocation.
- Server responsibilities remain limited to account/device authentication, public key material publication, opaque envelope routing and delivery metadata. No plaintext or private identity/session keys may reach the server.
- Key verification, device addition/removal, stale prekey handling, group membership changes, recovery, downgrade resistance and replay handling require explicit test coverage.
- Do not use packages that merely claim Signal compatibility unless their implementation, maintenance, licensing and security posture are independently reviewed.

## Recommended next steps

1. Build a minimal browser-target OpenMLS WASM proof-of-concept on a pinned release; verify wasm32-unknown-unknown output, JS randomness/time bindings, browser storage adapter and test vectors.
2. In parallel, ask whether the project accepts the AGPL obligations and whether a supported browser-compatible libsignal build is available. Do not bundle the Node package into the page.
3. Choose 1:1 and group protocol boundaries only after the above results; do not assume Signal+MLS hybrid is automatically interoperable.
4. Add a dependency inventory, SBOM, reproducible build, pinned versions, security advisory monitoring and independent protocol review.
5. Keep the UI explicitly marked as a prototype until encrypted message exchange, identity verification, multi-device revocation and adversarial tests pass.

## Current decision

**Selection remains deferred.** OpenMLS is the better next browser/WASM PoC candidate for group messaging based on its documented WASM path. libsignal remains a candidate for 1:1 only if its unsupported external-use warning, AGPL licensing and browser distribution constraints are resolved. No production E2EE implementation has been integrated.
