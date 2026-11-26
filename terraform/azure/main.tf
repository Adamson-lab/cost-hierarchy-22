# Azure: management groups carry governance + budgets; billing scope (MCA profile / invoice section or EA department) is set at the billing plane, not here.
terraform {
  required_providers { azurerm = { source = "hashicorp/azurerm", version = ">= 3.100" } }
}
provider "azurerm" { features {} }

variable "tenant_root_mg" { type = string }
variable "finops_email"   { type = string }
variable "business_units" {
  type = map(object({ monthly_budget = number, subscription_ids = list(string) }))
  default = {
    retail   = { monthly_budget = 21000, subscription_ids = [] }
    treasury = { monthly_budget = 21000, subscription_ids = [] }
  }
}

resource "azurerm_management_group" "bu" {
  for_each                   = var.business_units
  display_name               = "bu-${each.key}"
  parent_management_group_id = var.tenant_root_mg
  subscription_ids           = each.value.subscription_ids
}

resource "azurerm_consumption_budget_management_group" "bu" {
  for_each            = var.business_units
  name                = "bu-${each.key}-monthly"
  management_group_id = azurerm_management_group.bu[each.key].id
  amount              = each.value.monthly_budget
  time_grain          = "Monthly"
  time_period { start_date = "2026-12-01T00:00:00Z" }
  notification {
    enabled        = true
    threshold      = 80
    operator       = "GreaterThan"
    threshold_type = "Forecasted"
    contact_emails = [var.finops_email]
  }
  notification {
    enabled        = true
    threshold      = 100
    operator       = "GreaterThan"
    threshold_type = "Actual"
    contact_emails = [var.finops_email]
  }
}
