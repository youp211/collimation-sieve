# timestamps/

OpenTimestamps receipts for signed release tags.

`<version>.tag` is the tag object as git stored it; `<version>.tag.ots` is the
attestation over it. **The .ots file is the only proof the timestamp exists.**
Lose it and the signature still proves who, but nothing proves when.

A fresh stamp is PENDING until a Bitcoin block confirms it. Run
`./release.sh --upgrade` a few hours later and commit the result.

Verify: `ots verify <version>.tag.ots`
