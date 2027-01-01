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
}

# Leave repository-specific labels and their issue assignments intact.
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
