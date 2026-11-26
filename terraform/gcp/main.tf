# GCP: folders mirror BUs; projects are linked to one Cloud Billing account; budgets are scoped per BU folder.
terraform {
  required_providers { google = { source = "hashicorp/google", version = ">= 5.20" } }
}
variable "org_id"             { type = string }
variable "billing_account_id" { type = string }
variable "business_units" {
  type    = map(object({ monthly_budget_usd = number }))
  default = { retail = { monthly_budget_usd = 76000 }, markets = { monthly_budget_usd = 88000 } }
}

resource "google_folder" "bu" {
  for_each     = var.business_units
  display_name = "bu-${each.key}"
  parent       = "organizations/${var.org_id}"
}

resource "google_billing_budget" "bu" {
  for_each        = var.business_units
  billing_account = var.billing_account_id
  display_name    = "bu-${each.key}-monthly"
  budget_filter {
    resource_ancestors = [google_folder.bu[each.key].name]
  }
  amount {
    specified_amount {
      currency_code = "USD"
      units         = tostring(each.value.monthly_budget_usd)
    }
  }
  threshold_rules { threshold_percent = 0.8 }
  threshold_rules {
    threshold_percent = 1.0
    spend_basis       = "FORECASTED_SPEND"
  }
}
