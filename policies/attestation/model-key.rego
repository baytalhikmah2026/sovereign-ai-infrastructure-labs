# Lab 53: who may receive which secret from the Key Broker Service (Trustee v0.23.0).
# A request reaches this policy only after its attestation evidence has been checked.
package policy

default allow := false

# Model keys live under default/model-key/... and are released to attested workloads.
# Lab only: this also accepts the "sample" attester (no TEE hardware). A real bank adds
# a rule that the evidence comes from real hardware (SEV-SNP, TDX) with approved measurements.
allow if {
	data.plugin == "resource"
	data["resource-path"][0] == "default"
	data["resource-path"][1] == "model-key"
}
