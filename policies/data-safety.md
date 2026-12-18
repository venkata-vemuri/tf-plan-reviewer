# Replacing or deleting stateful resources

Data safety review: a database, bucket, table or volume that is deleted or replaced loses its data.

## Why it matters
When Terraform shows a database, bucket, table or volume as replaced, it deletes the old one and creates a
new empty one. Data stored in the old resource is lost unless it was backed up.

## What to ask the author
Is there a recent snapshot or backup? Can the change be made in place instead? Should the resource have
prevent_destroy set so a plan like this fails early?
