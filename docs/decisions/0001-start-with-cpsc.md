# 1. Start with CPSC and match on text

Date: 2026-12-27

## Decision

The first version uses CPSC recalls only. It matches on product name and
description, with model numbers as extra evidence.

## Why

CPSC covers what thrift stores and daycares handle most: cribs, toys and
furniture. The feed is open and every record has a name, date and official link.

In the 90-day sample, none of the 117 recalls had a barcode or model in the
fields meant for them. Text extraction found a model in 56. A matcher that needed
a barcode would find almost nothing.

## Trade-off

Food pantries get little from the first version. They need USDA and FDA data,
which comes in a later stage.
