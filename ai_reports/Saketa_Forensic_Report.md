# Risk Assessment Report: Saketa Migration Tool & Governance Services
**Report Generated on: March 20, 2026**

---

## 1. Executive Summary
**Overall Risk Score: 🔴 CRITICAL**

The current state of the *SaketaMigrator* and *Saketa.SKGovernance.Services* ecosystems presents an imminent threat to production stability. The convergence of **architectural technical debt** (outdated libraries) and **imminent platform policy enforcement** (MFA requirements & Azure service retirements) creates a high-probability failure scenario within the next 30 days.

*   **Policy Deadline Proximity**: 30 days (April 2026).
*   **Dependency Debt**: 4 high-risk packages (2+ major versions behind); 3 critical legacy packages.
*   **Primary Risk Vectors**: Unauthorized access (401/900421) due to MFA enforcement and potential service outage due to legacy Azure infrastructure.

---

## 2. Verified Deprecated Dependencies
These packages have been flagged as deprecated and present an active maintenance risk.

| Package Name | Installed | Verification Status | Source Location |
| :--- | :--- | :--- | :--- |
| **Microsoft.IdentityModel.Clients.ActiveDirectory** | 5.2.7.0 | ⚠️ Unmaintained | `.../Saketa.SKGovernance.Services/app.config` |
| **BouncyCastle.Crypto** | 1.8.1.0 | ⚠️ Unmaintained | `.../Saketa.SKGovernance.Services/app.config` |
| **Microsoft.Azure.KeyVault.Core** | 3.0.5.0 | ⚠️ Unmaintained | `.../Saketa.SharePoint.Client/app.config` |

---

## 3. Watchtower Policy Sync
We have mapped the March 2026 live policy updates against our current infrastructure.

| Policy Update | Deadline | Impact on Saketa Tools |
| :--- | :--- | :--- |
| **Partner Center MFA Enforcement** | **April 2026** | **BLOCKING.** Any tool using this API without MFA will return a 401/900421. |
| **Azure App Gateway v1 Retirement** | **April 2026** | **BLOCKING.** Risk of service disruption to hybrid migration pathways. |
| **.NET 9 End of Servicing** | May 2026 | **MODERATE.** Security exposure for current project dependencies. |
| **Azure Functions 1.0 EoS** | Sept 2026 | **HIGH.** Potential outage of automated governance event hooks. |

**Strategic Alignment:** The reliance on *Microsoft.IdentityModel.Clients.ActiveDirectory* is directly correlated with the **Partner Center MFA enforcement failure**. This library does not natively support modern Conditional Access policies, rendering the tool unable to bypass the 900421 error code.

---

## 4. Engineering Roadmap: Remediation Plan

### Phase I: Immediate Response (Days 1–30)
1.  **Authentication Modernization**: 
    *   **Action**: Deprecate `Microsoft.IdentityModel.Clients.ActiveDirectory` (ADAL).
    *   **Migration**: Replace with `Microsoft.Identity.Client` (MSAL.NET) to enable MFA/Conditional Access compatibility before the April 2026 Partner Center API update.
2.  **Infrastructure Migration**:
    *   **Action**: Audit App Gateway usage. If v1 is detected, initiate immediate lift-and-shift to Azure Application Gateway v2 SKU.
3.  **Credential Purge**:
    *   **Action**: Rotate all secrets currently stored in `app.config` that were previously handled by the deprecated `Microsoft.Azure.KeyVault.Core`.

### Phase II: Technical Debt Reduction (Days 31–90)
1.  **Framework Upgrade**:
    *   **Action**: Address the **CRITICAL** version gaps identified in `AutoMapper` (10 versions behind) and `Autofac` (5 versions behind).
    *   **Logic Change**: These major version jumps will require a breaking-change refactor of the dependency injection and object-mapping layers in `Saketa.SKGovernance.Services`.
2.  **Governance Modernization**:
    *   **Action**: Begin refactoring any `Azure Functions 1.0` triggers to the `.NET Isolated Worker` model (supporting .NET 8/9+) in anticipation of the September 2026 shutdown.

### Phase III: Long-term Lifecycle Management
*   Establish a monthly audit cadence for *Newtonsoft.Json* and *Microsoft.Graph.Core* to ensure the tool remains within the (N-1) major version support policy.

---
**Auditor Signature:** *Cloud Platform Risk Architect*
**Compliance Status:** *Non-Compliant - Immediate Action Required.*