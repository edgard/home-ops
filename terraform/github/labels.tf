locals {
  issue_labels = {
    bug = {
      color       = "d73a4a"
      description = "Something isn't working"
    }
    documentation = {
      color       = "0075ca"
      description = "Improvements or additions to documentation"
    }
    duplicate = {
      color       = "cfd3d7"
      description = "This issue or pull request already exists"
    }
    enhancement = {
      color       = "a2eeef"
      description = "New feature or request"
    }
    "good first issue" = {
      color       = "7057ff"
      description = "Good for newcomers"
    }
    "help wanted" = {
      color       = "008672"
      description = "Extra attention is needed"
    }
    invalid = {
      color       = "e4e669"
      description = "This doesn't seem right"
    }
    question = {
      color       = "d876e3"
      description = "Further information is requested"
    }
    wontfix = {
      color       = "ffffff"
      description = "This will not be worked on"
    }
  }

  project_labels = {
    ".github:accessibility" = {
      color       = "f143ab"
      description = "Barrier affecting people with disabilities"
    }
    "home-ops:renovate/manual-review" = {
      color       = "ededed"
      description = null
    }
    "iperf3_exporter:autorelease: pending" = {
      color       = "ededed"
      description = null
    }
    "iperf3_exporter:autorelease: tagged" = {
      color       = "ededed"
      description = null
    }
    "iperf3_exporter:dependencies" = {
      color       = "0366d6"
      description = "Pull requests that update a dependency file"
    }
    "iperf3_exporter:go" = {
      color       = "16e2e2"
      description = "Pull requests that update go code"
    }
  }
}

resource "github_issue_label" "common" {
  for_each = {
    for pair in setproduct(keys(local.repositories), keys(local.issue_labels)) :
    "${pair[0]}:${pair[1]}" => { repository = pair[0], name = pair[1] }
  }

  repository  = github_repository.public[each.value.repository].name
  name        = each.value.name
  color       = local.issue_labels[each.value.name].color
  description = local.issue_labels[each.value.name].description

  lifecycle {
    prevent_destroy = true
  }
}

# Split at the first colon only. Release Please uses colons in its label names.
resource "github_issue_label" "project" {
  for_each = local.project_labels

  repository  = github_repository.public[split(":", each.key)[0]].name
  name        = regex("^[^:]+:(.+)$", each.key)[0]
  color       = each.value.color
  description = each.value.description

  lifecycle {
    prevent_destroy = true
  }
}
