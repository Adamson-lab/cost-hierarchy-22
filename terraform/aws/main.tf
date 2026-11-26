# AWS: management account = payer. OUs mirror the BU layer; a Cost Category maps accounts -> BU for CUR/Cost Explorer.
terraform {
  required_providers { aws = { source = "hashicorp/aws", version = ">= 5.40" } }
}

variable "business_units" {
  type = map(object({ monthly_budget_usd = number, accounts = list(string) }))
  default = {
    retail   = { monthly_budget_usd = 120000, accounts = ["111111111111", "111111111112", "111111111113"] }
    treasury = { monthly_budget_usd = 45000,  accounts = ["222222222221"] }
    markets  = { monthly_budget_usd = 90000,  accounts = ["333333333331"] }
  }
}
variable "finops_email" { type = string }

data "aws_organizations_organization" "org" {}

resource "aws_organizations_organizational_unit" "bu" {
  for_each  = var.business_units
  name      = "bu-${each.key}"
  parent_id = data.aws_organizations_organization.org.roots[0].id
}

resource "aws_organizations_organizational_unit" "shared" {
  name      = "bu-platform-shared"
  parent_id = data.aws_organizations_organization.org.roots[0].id
}

resource "aws_ce_cost_category" "bu" {
  name         = "BusinessUnit"
  rule_version = "CostCategoryExpression.v1"
  dynamic "rule" {
    for_each = var.business_units
    content {
      value = rule.key
      rule {
        dimension {
          key           = "LINKED_ACCOUNT"
          values        = rule.value.accounts
          match_options = ["EQUALS"]
        }
      }
    }
  }
  default_value = "unallocated"
}

resource "aws_budgets_budget" "bu" {
  for_each     = var.business_units
  name         = "bu-${each.key}-monthly"
  budget_type  = "COST"
  limit_amount = tostring(each.value.monthly_budget_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"
  cost_filter {
    name   = "LinkedAccount"
    values = each.value.accounts
  }
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.finops_email]
  }
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.finops_email]
  }
}

resource "aws_ce_anomaly_monitor" "by_account" {
  name              = "per-linked-account"
  monitor_type      = "DIMENSIONAL"
  monitor_dimension = "SERVICE"
}

resource "aws_ce_anomaly_subscription" "daily" {
  name             = "finops-daily"
  frequency        = "DAILY"
  monitor_arn_list = [aws_ce_anomaly_monitor.by_account.arn]
  subscriber {
    type    = "EMAIL"
    address = var.finops_email
  }
  threshold_expression {
    dimension {
      key           = "ANOMALY_TOTAL_IMPACT_ABSOLUTE"
      match_options = ["GREATER_THAN_OR_EQUAL"]
      values        = ["500"]
    }
  }
}
