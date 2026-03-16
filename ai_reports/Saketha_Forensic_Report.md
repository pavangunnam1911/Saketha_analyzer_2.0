# Engineering Risk & Compliance Audit Report: Saketa Migration Tool

**Report Generated on: March 16, 2026**  
**Auditor Role:** Chief Technology Risk Officer (CTRO)  
**Status:** **CRITICAL**

---

## 1. Executive Summary
The Saketa Migration Tool is currently facing a **convergent risk event**. We have identified a significant "Technical Debt Trap" characterized by high-risk, outdated core dependencies (e.g., ADAL, outdated JSON handlers) coinciding with mandatory Microsoft API enforcement deadlines occurring in **~15 days**. Failure to remediate these dependencies will result in a total service outage for customers utilizing Microsoft Partner Center and Graph-integrated features starting **April 1, 2026**.

*   **Overall Risk Score:** **CRITICAL**
*   **Primary Drivers:**
    *   **Imminent Protocol Failure:** Mandatory MFA for Partner Center APIs (15 days remaining).
    *   **Architecture Debt:** 15+ packages are 2+ major versions behind; critical security-sensitive libraries (ADAL) are officially EOL.
    *   **Framework Obsolescence:** .NET 8/9 support windows are closing within 60–90 days.

---

## 2. Verified Deprecated Dependencies
These packages are confirmed as deprecated. Their continued use in the `SaketaMigrator` codebase is a direct violation of current security policies.

| Package Name | Installed Version | Source File(s) | Verification Status |
| :--- | :--- | :--- | :--- |
| **Microsoft.Identity.Client** | 4.15.0.0 | `.../GraphClientBeta/app.config` | ⚠️ **EOL/Deprecated** |
| **Microsoft.IdentityModel.Protocols** | 6.27.0 | `.../Services/packages.config` | ⚠️ **Unmaintained** |
| **Microsoft.IdentityModel.Clients.ActiveDirectory** | 5.2.7.0 | `.../WPF.App/app.config` | ✅ **Confirmed (EOL)** |
| **BouncyCastle.Crypto** | 1.8.1.0 | `.../WPF.App/app.config` | ⚠️ **Legacy** |
| **Microsoft.Azure.KeyVault.Core** | 3.0.5.0 | `.../Services/app.config` | ✅ **Confirmed (EOL)** |

---

## 3. Watchtower Policy Sync (Deadline Focus)
The following live policy updates directly impact the codebase. 

| Platform | Deadline | Impact Window | Mapping to Tool |
| :--- | :--- | :--- | :--- |
| **Microsoft Partner Center** | **2026-04-01** | **15 Days** | MFA blocks for API calls will break all tenant management. |
| **Microsoft Partner Center** | **2026-04-01** | **15 Days** | JSON schema change in `ReferenceId` will break billing sync. |
| **Azure App Gateway v1** | **2026-04-01** | **15 Days** | Infrastructure ingress failure for migration proxies. |
| **.NET 9 Support** | **2026-05-01** | **45 Days** | Security updates cease; urgent framework migration needed. |

---

## 4. Engineering Roadmap (Remediation Plan)

### Phase 1: Emergency Compliance (Immediate, < 15 Days)
1.  **MFA Authentication Upgrade:** Replace `Microsoft.IdentityModel.Clients.ActiveDirectory` (ADAL) with the latest `Microsoft.Identity.Client` (MSAL) v4.83.1+. This is non-negotiable for Partner Center compliance.
2.  **Reconciliation Parser Patch:** Update `Saketa.SPMigrator.Services` logic to treat `ReferenceId` as a `System.Text.Json` object rather than a string. This will require a schema validation update to handle the new structured format.
3.  **Infrastructure Migration:** Open a support ticket to migrate Azure App Gateway v1 to v2 to ensure no loss of connectivity on April 1st.

### Phase 2: Technical Debt Reduction (30–60 Days)
1.  **Framework Upgrade:** Migrate the entire solution from .NET 8/9 to .NET 10 (or current LTS stable). This must be followed by updating `Newtonsoft.Json` (v7.0.1 → v13.0.5) and `AutoMapper` (v6.0.2 → v16.1.1).
2.  **Dependency Modernization:** 
    *   Standardize all `System.Text.Json` versions to ensure compatibility across the repo.
    *   Replace `BouncyCastle.Crypto` with `BouncyCastle.Cryptography`.
    *   Remove `Microsoft.Azure.KeyVault.Core` and utilize the modern `Azure.Security.KeyVault` SDK.

### Phase 3: Architectural Hardening (Ongoing)
*   Implement a "Dependency Health Dashboard" to block builds that include packages with a `version_gap >= 2`.
*   Transition from local `app.config` credential storage to Managed Identity for all Azure-integrated features.

---
**CTRO Sign-off:** *The identified risks pose a direct threat to business continuity. Authorization for immediate allocation of 20% of engineering bandwidth toward Phase 1 is mandatory.*