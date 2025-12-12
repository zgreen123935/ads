#!/usr/bin/env python3
"""
Google Ads Bulk Upload Generator

Takes natural language instructions and generates Google Ads bulk upload CSV files.
Supports: Campaigns, Ad Groups, Responsive Search Ads, Responsive Display Ads, Negative Keywords
"""

import csv
import json
import os
import re
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime
from enum import Enum


class ValidationSeverity(Enum):
    """Severity level for validation issues"""
    ERROR = "error"      # Will cause upload to fail
    WARNING = "warning"  # May cause issues or suboptimal performance


@dataclass
class ValidationIssue:
    """Represents a single validation issue"""
    severity: ValidationSeverity
    entity_type: str  # Campaign, Ad Group, RSA, RDA, Negative Keyword
    entity_name: str
    field: str
    message: str
    value: str = ""
    suggestion: str = ""

    def __str__(self):
        prefix = "ERROR" if self.severity == ValidationSeverity.ERROR else "WARNING"
        msg = f"[{prefix}] {self.entity_type} '{self.entity_name}' - {self.field}: {self.message}"
        if self.value:
            msg += f" (value: '{self.value[:50]}{'...' if len(self.value) > 50 else ''}')"
        if self.suggestion:
            msg += f" Suggestion: {self.suggestion}"
        return msg


@dataclass
class ValidationResult:
    """Result of validation containing all issues found"""
    issues: list = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        return any(i.severity == ValidationSeverity.ERROR for i in self.issues)

    @property
    def has_warnings(self) -> bool:
        return any(i.severity == ValidationSeverity.WARNING for i in self.issues)

    @property
    def errors(self) -> list:
        return [i for i in self.issues if i.severity == ValidationSeverity.ERROR]

    @property
    def warnings(self) -> list:
        return [i for i in self.issues if i.severity == ValidationSeverity.WARNING]

    def add(self, issue: ValidationIssue):
        self.issues.append(issue)

    def merge(self, other: 'ValidationResult'):
        self.issues.extend(other.issues)

    def __str__(self):
        if not self.issues:
            return "Validation passed with no issues."
        lines = [f"Found {len(self.errors)} error(s) and {len(self.warnings)} warning(s):"]
        for issue in self.issues:
            lines.append(f"  {issue}")
        return "\n".join(lines)


class GoogleAdsLimits:
    """Google Ads character limits and constraints"""

    # Campaign limits
    CAMPAIGN_NAME_MAX = 128

    # Ad Group limits
    AD_GROUP_NAME_MAX = 255

    # Responsive Search Ad limits
    RSA_HEADLINE_MAX = 30
    RSA_HEADLINE_MIN_COUNT = 3
    RSA_HEADLINE_MAX_COUNT = 15
    RSA_DESCRIPTION_MAX = 90
    RSA_DESCRIPTION_MIN_COUNT = 2
    RSA_DESCRIPTION_MAX_COUNT = 4
    RSA_PATH_MAX = 15

    # Responsive Display Ad limits
    RDA_HEADLINE_MAX = 30
    RDA_HEADLINE_MIN_COUNT = 1
    RDA_HEADLINE_MAX_COUNT = 5
    RDA_LONG_HEADLINE_MAX = 90
    RDA_DESCRIPTION_MAX = 90
    RDA_DESCRIPTION_MIN_COUNT = 1
    RDA_DESCRIPTION_MAX_COUNT = 5
    RDA_BUSINESS_NAME_MAX = 25

    # Negative Keyword limits
    NEGATIVE_KEYWORD_MAX = 80

    # URL limits
    FINAL_URL_MAX = 2048
    PATH_MAX = 15
    TRACKING_TEMPLATE_MAX = 2048

    # Valid values
    VALID_ACTIONS = {"Add", "Edit", "Remove"}
    VALID_STATUSES = {"Enabled", "Paused", "Removed"}
    VALID_CAMPAIGN_TYPES = {"Search", "Display", "Video", "Shopping", "App",
                           "Smart", "Hotel", "Demand Gen", "Performance Max"}
    VALID_AD_GROUP_TYPES = {"Standard", "Dynamic", "Display", "Display engagement",
                           "Shopping - Product", "Shopping - Showcase", "Shopping - Smart",
                           "In-stream", "In-feed video", "Bumper", "Non-skippable",
                           "Hotel", "Hotels - Property promotion", "Efficient reach",
                           "Responsive video ad"}
    VALID_MATCH_TYPES = {"Exact match", "Phrase match", "Broad match"}
    VALID_HEADLINE_POSITIONS = {1, 2, 3}
    VALID_DESCRIPTION_POSITIONS = {1, 2}
    VALID_BID_STRATEGIES = {
        "CPC (enhanced)", "Manual CPC", "cpc", "Viewable CPM", "cpm",
        "CPA (target)", "Maximize clicks", "Target ROAS", "Target CPA",
        "Maximize Conversions", "Maximize Conversion Value", "Target CPC",
        "Target CPM", "CPC%", "Target Impression Share", "Commission",
        "Target Position", "Share of voice", "Target CPV", "Fixed CPM"
    }


@dataclass
class Campaign:
    """Campaign configuration"""
    name: str
    action: str = "Add"  # Add, Edit, Remove
    status: str = "Enabled"  # Enabled, Paused, Removed
    campaign_id: Optional[str] = None
    campaign_type: str = "Search"  # Search, Display, Video
    networks: Optional[str] = None
    budget: Optional[str] = None
    bid_strategy_type: Optional[str] = None
    target_cpa: Optional[str] = None
    target_roas: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    language: Optional[str] = None
    location: Optional[str] = None


@dataclass
class AdGroup:
    """Ad Group configuration"""
    campaign: str
    name: str
    action: str = "Add"
    status: str = "Enabled"
    campaign_id: Optional[str] = None
    ad_group_id: Optional[str] = None
    ad_group_type: str = "Standard"
    default_max_cpc: Optional[str] = None
    target_cpa: Optional[str] = None


@dataclass
class ResponsiveSearchAd:
    """Responsive Search Ad configuration"""
    campaign: str
    ad_group: str
    headlines: list = field(default_factory=list)  # Up to 15
    descriptions: list = field(default_factory=list)  # Up to 4
    final_url: str = ""
    action: str = "Add"
    status: str = "Enabled"
    campaign_id: Optional[str] = None
    ad_group_id: Optional[str] = None
    ad_id: Optional[str] = None
    path1: Optional[str] = None
    path2: Optional[str] = None
    headline_positions: list = field(default_factory=list)
    description_positions: list = field(default_factory=list)


@dataclass
class ResponsiveDisplayAd:
    """Responsive Display Ad configuration"""
    campaign: str
    ad_group: str
    headlines: list = field(default_factory=list)  # Up to 5
    long_headline: str = ""
    descriptions: list = field(default_factory=list)  # Up to 5
    final_url: str = ""
    business_name: str = ""
    image_id: Optional[str] = None
    square_image_id: Optional[str] = None
    action: str = "Add"
    status: str = "Enabled"
    campaign_id: Optional[str] = None
    ad_group_id: Optional[str] = None
    ad_id: Optional[str] = None
    logo_id: Optional[str] = None
    video_id: Optional[str] = None
    call_to_action: Optional[str] = None


@dataclass
class NegativeKeyword:
    """Negative Keyword configuration"""
    campaign: str
    ad_group: str
    keyword: str
    match_type: str = "Exact match"  # Exact match, Phrase match, Broad match
    action: str = "Add"
    status: str = "Enabled"
    level: str = "Ad group"  # Ad group, Campaign
    campaign_id: Optional[str] = None
    ad_group_id: Optional[str] = None
    keyword_id: Optional[str] = None


@dataclass
class PositiveKeyword:
    """Positive Keyword configuration"""
    campaign: str
    ad_group: str
    keyword: str
    match_type: str = "Phrase match"  # Exact match, Phrase match, Broad match
    action: str = "Add"
    status: str = "Enabled"
    campaign_id: Optional[str] = None
    ad_group_id: Optional[str] = None
    keyword_id: Optional[str] = None
    max_cpc: Optional[str] = None


class GoogleAdsValidator:
    """Validates Google Ads entities against platform requirements"""

    # Patterns for validation
    URL_PATTERN = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
        r'localhost|'  # localhost
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # or IP
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)

    DATE_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}$')

    # Characters that may cause issues
    PROHIBITED_CHARS = ['<', '>', '`', '"']
    EXCESSIVE_PUNCTUATION_PATTERN = re.compile(r'[!?.]{2,}')
    EXCESSIVE_CAPS_THRESHOLD = 0.8  # 80% caps is considered excessive

    @classmethod
    def validate_campaign(cls, campaign: 'Campaign') -> ValidationResult:
        """Validate a campaign"""
        result = ValidationResult()
        name = campaign.name

        # Required field check
        if not name:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Campaign", name or "(unnamed)",
                "name", "Campaign name is required"
            ))
            return result

        # Name length
        if len(name) > GoogleAdsLimits.CAMPAIGN_NAME_MAX:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Campaign", name, "name",
                f"Campaign name exceeds {GoogleAdsLimits.CAMPAIGN_NAME_MAX} characters",
                value=name,
                suggestion=f"Shorten to {GoogleAdsLimits.CAMPAIGN_NAME_MAX} characters or less"
            ))

        # Action validation
        if campaign.action not in GoogleAdsLimits.VALID_ACTIONS:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Campaign", name, "action",
                f"Invalid action '{campaign.action}'",
                value=campaign.action,
                suggestion=f"Use one of: {', '.join(GoogleAdsLimits.VALID_ACTIONS)}"
            ))

        # Status validation
        if campaign.status not in GoogleAdsLimits.VALID_STATUSES:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Campaign", name, "status",
                f"Invalid status '{campaign.status}'",
                value=campaign.status,
                suggestion=f"Use one of: {', '.join(GoogleAdsLimits.VALID_STATUSES)}"
            ))

        # Campaign type validation
        if campaign.campaign_type not in GoogleAdsLimits.VALID_CAMPAIGN_TYPES:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Campaign", name, "campaign_type",
                f"Invalid campaign type '{campaign.campaign_type}'",
                value=campaign.campaign_type,
                suggestion=f"Use one of: {', '.join(GoogleAdsLimits.VALID_CAMPAIGN_TYPES)}"
            ))

        # Budget validation
        if campaign.budget:
            try:
                budget_val = float(campaign.budget)
                if budget_val <= 0:
                    result.add(ValidationIssue(
                        ValidationSeverity.ERROR, "Campaign", name, "budget",
                        "Budget must be greater than 0",
                        value=campaign.budget
                    ))
            except ValueError:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "Campaign", name, "budget",
                    "Budget must be a valid number",
                    value=campaign.budget
                ))

        # Bid strategy validation
        if campaign.bid_strategy_type and campaign.bid_strategy_type not in GoogleAdsLimits.VALID_BID_STRATEGIES:
            result.add(ValidationIssue(
                ValidationSeverity.WARNING, "Campaign", name, "bid_strategy_type",
                f"Bid strategy '{campaign.bid_strategy_type}' may not be valid",
                value=campaign.bid_strategy_type
            ))

        # Date validation
        for date_field, date_value in [("start_date", campaign.start_date), ("end_date", campaign.end_date)]:
            if date_value and not cls.DATE_PATTERN.match(date_value):
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "Campaign", name, date_field,
                    "Date must be in YYYY-MM-DD format",
                    value=date_value
                ))

        # Required fields for Add action
        if campaign.action == "Add":
            if not campaign.budget:
                result.add(ValidationIssue(
                    ValidationSeverity.WARNING, "Campaign", name, "budget",
                    "Budget is recommended for new campaigns"
                ))

        # Edit/Remove requires ID
        if campaign.action in ("Edit", "Remove") and not campaign.campaign_id:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Campaign", name, "campaign_id",
                f"Campaign ID is required for {campaign.action} action"
            ))

        return result

    @classmethod
    def validate_ad_group(cls, ad_group: 'AdGroup') -> ValidationResult:
        """Validate an ad group"""
        result = ValidationResult()
        name = ad_group.name

        # Required fields
        if not name:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Ad Group", name or "(unnamed)",
                "name", "Ad group name is required"
            ))

        if not ad_group.campaign:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Ad Group", name or "(unnamed)",
                "campaign", "Campaign name is required"
            ))

        if not name:
            return result

        # Name length
        if len(name) > GoogleAdsLimits.AD_GROUP_NAME_MAX:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Ad Group", name, "name",
                f"Ad group name exceeds {GoogleAdsLimits.AD_GROUP_NAME_MAX} characters",
                value=name
            ))

        # Action validation
        if ad_group.action not in GoogleAdsLimits.VALID_ACTIONS:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Ad Group", name, "action",
                f"Invalid action '{ad_group.action}'",
                value=ad_group.action
            ))

        # Status validation
        if ad_group.status not in GoogleAdsLimits.VALID_STATUSES:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Ad Group", name, "status",
                f"Invalid status '{ad_group.status}'",
                value=ad_group.status
            ))

        # Ad group type validation
        if ad_group.ad_group_type not in GoogleAdsLimits.VALID_AD_GROUP_TYPES:
            result.add(ValidationIssue(
                ValidationSeverity.WARNING, "Ad Group", name, "ad_group_type",
                f"Ad group type '{ad_group.ad_group_type}' may not be valid",
                value=ad_group.ad_group_type
            ))

        # CPC validation
        if ad_group.default_max_cpc:
            try:
                cpc_val = float(ad_group.default_max_cpc)
                if cpc_val <= 0:
                    result.add(ValidationIssue(
                        ValidationSeverity.ERROR, "Ad Group", name, "default_max_cpc",
                        "Max CPC must be greater than 0",
                        value=ad_group.default_max_cpc
                    ))
            except ValueError:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "Ad Group", name, "default_max_cpc",
                    "Max CPC must be a valid number",
                    value=ad_group.default_max_cpc
                ))

        # Edit/Remove requires ID
        if ad_group.action in ("Edit", "Remove") and not ad_group.ad_group_id:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Ad Group", name, "ad_group_id",
                f"Ad group ID is required for {ad_group.action} action"
            ))

        return result

    @classmethod
    def _validate_text_quality(cls, text: str, entity_type: str, entity_name: str,
                               field: str, result: ValidationResult):
        """Check text quality issues common across ad copy"""
        # Prohibited characters
        for char in cls.PROHIBITED_CHARS:
            if char in text:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, entity_type, entity_name, field,
                    f"Contains prohibited character '{char}'",
                    value=text
                ))

        # Excessive punctuation
        if cls.EXCESSIVE_PUNCTUATION_PATTERN.search(text):
            result.add(ValidationIssue(
                ValidationSeverity.WARNING, entity_type, entity_name, field,
                "Contains excessive punctuation (may be disapproved)",
                value=text
            ))

        # Excessive caps
        alpha_chars = [c for c in text if c.isalpha()]
        if alpha_chars:
            caps_ratio = sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)
            if caps_ratio > cls.EXCESSIVE_CAPS_THRESHOLD:
                result.add(ValidationIssue(
                    ValidationSeverity.WARNING, entity_type, entity_name, field,
                    "Excessive capitalization may violate ad policies",
                    value=text
                ))

    @classmethod
    def validate_responsive_search_ad(cls, rsa: 'ResponsiveSearchAd') -> ValidationResult:
        """Validate a responsive search ad"""
        result = ValidationResult()
        name = f"{rsa.campaign}/{rsa.ad_group}"

        # Required fields
        if not rsa.campaign:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RSA", name, "campaign",
                "Campaign name is required"
            ))

        if not rsa.ad_group:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RSA", name, "ad_group",
                "Ad group name is required"
            ))

        # Headline count validation
        headline_count = len(rsa.headlines)
        if headline_count < GoogleAdsLimits.RSA_HEADLINE_MIN_COUNT:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RSA", name, "headlines",
                f"Minimum {GoogleAdsLimits.RSA_HEADLINE_MIN_COUNT} headlines required, found {headline_count}",
                suggestion=f"Add at least {GoogleAdsLimits.RSA_HEADLINE_MIN_COUNT - headline_count} more headline(s)"
            ))

        if headline_count > GoogleAdsLimits.RSA_HEADLINE_MAX_COUNT:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RSA", name, "headlines",
                f"Maximum {GoogleAdsLimits.RSA_HEADLINE_MAX_COUNT} headlines allowed, found {headline_count}"
            ))

        # Validate each headline
        for i, headline in enumerate(rsa.headlines):
            if len(headline) > GoogleAdsLimits.RSA_HEADLINE_MAX:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RSA", name, f"Headline {i+1}",
                    f"Exceeds {GoogleAdsLimits.RSA_HEADLINE_MAX} character limit ({len(headline)} chars)",
                    value=headline,
                    suggestion=f"Shorten by {len(headline) - GoogleAdsLimits.RSA_HEADLINE_MAX} character(s)"
                ))
            if headline:
                cls._validate_text_quality(headline, "RSA", name, f"Headline {i+1}", result)

        # Check for duplicate headlines
        seen_headlines = set()
        for i, headline in enumerate(rsa.headlines):
            normalized = headline.lower().strip()
            if normalized in seen_headlines:
                result.add(ValidationIssue(
                    ValidationSeverity.WARNING, "RSA", name, f"Headline {i+1}",
                    "Duplicate headline detected (reduces ad combinations)",
                    value=headline
                ))
            seen_headlines.add(normalized)

        # Description count validation
        desc_count = len(rsa.descriptions)
        if desc_count < GoogleAdsLimits.RSA_DESCRIPTION_MIN_COUNT:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RSA", name, "descriptions",
                f"Minimum {GoogleAdsLimits.RSA_DESCRIPTION_MIN_COUNT} descriptions required, found {desc_count}",
                suggestion=f"Add at least {GoogleAdsLimits.RSA_DESCRIPTION_MIN_COUNT - desc_count} more description(s)"
            ))

        if desc_count > GoogleAdsLimits.RSA_DESCRIPTION_MAX_COUNT:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RSA", name, "descriptions",
                f"Maximum {GoogleAdsLimits.RSA_DESCRIPTION_MAX_COUNT} descriptions allowed, found {desc_count}"
            ))

        # Validate each description
        for i, desc in enumerate(rsa.descriptions):
            if len(desc) > GoogleAdsLimits.RSA_DESCRIPTION_MAX:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RSA", name, f"Description {i+1}",
                    f"Exceeds {GoogleAdsLimits.RSA_DESCRIPTION_MAX} character limit ({len(desc)} chars)",
                    value=desc,
                    suggestion=f"Shorten by {len(desc) - GoogleAdsLimits.RSA_DESCRIPTION_MAX} character(s)"
                ))
            if desc:
                cls._validate_text_quality(desc, "RSA", name, f"Description {i+1}", result)

        # Final URL validation
        if rsa.action == "Add":
            if not rsa.final_url:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RSA", name, "final_url",
                    "Final URL is required for new ads"
                ))
            elif not cls.URL_PATTERN.match(rsa.final_url):
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RSA", name, "final_url",
                    "Invalid URL format",
                    value=rsa.final_url,
                    suggestion="URL must start with http:// or https://"
                ))

        if rsa.final_url and len(rsa.final_url) > GoogleAdsLimits.FINAL_URL_MAX:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RSA", name, "final_url",
                f"URL exceeds {GoogleAdsLimits.FINAL_URL_MAX} character limit",
                value=rsa.final_url
            ))

        # Path validation
        for path_num, path in [(1, rsa.path1), (2, rsa.path2)]:
            if path and len(path) > GoogleAdsLimits.RSA_PATH_MAX:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RSA", name, f"path{path_num}",
                    f"Path exceeds {GoogleAdsLimits.RSA_PATH_MAX} character limit ({len(path)} chars)",
                    value=path
                ))

        # Headline position validation
        for i, pos in enumerate(rsa.headline_positions):
            if pos and pos not in GoogleAdsLimits.VALID_HEADLINE_POSITIONS:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RSA", name, f"Headline {i+1} position",
                    f"Invalid position {pos}",
                    suggestion="Valid positions are 1, 2, or 3"
                ))

        # Description position validation
        for i, pos in enumerate(rsa.description_positions):
            if pos and pos not in GoogleAdsLimits.VALID_DESCRIPTION_POSITIONS:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RSA", name, f"Description {i+1} position",
                    f"Invalid position {pos}",
                    suggestion="Valid positions are 1 or 2"
                ))

        # Recommendation: more headlines for better optimization
        if 3 <= headline_count < 8:
            result.add(ValidationIssue(
                ValidationSeverity.WARNING, "RSA", name, "headlines",
                f"Only {headline_count} headlines provided",
                suggestion="Google recommends at least 8-10 headlines for optimal performance"
            ))

        # Edit/Remove requires ID
        if rsa.action in ("Edit", "Remove") and not rsa.ad_id:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RSA", name, "ad_id",
                f"Ad ID is required for {rsa.action} action"
            ))

        return result

    @classmethod
    def validate_responsive_display_ad(cls, rda: 'ResponsiveDisplayAd') -> ValidationResult:
        """Validate a responsive display ad"""
        result = ValidationResult()
        name = f"{rda.campaign}/{rda.ad_group}"

        # Required fields
        if not rda.campaign:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RDA", name, "campaign",
                "Campaign name is required"
            ))

        if not rda.ad_group:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RDA", name, "ad_group",
                "Ad group name is required"
            ))

        # Headline validation
        headline_count = len(rda.headlines)
        if rda.action == "Add" and headline_count < GoogleAdsLimits.RDA_HEADLINE_MIN_COUNT:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RDA", name, "headlines",
                f"At least {GoogleAdsLimits.RDA_HEADLINE_MIN_COUNT} headline required"
            ))

        if headline_count > GoogleAdsLimits.RDA_HEADLINE_MAX_COUNT:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RDA", name, "headlines",
                f"Maximum {GoogleAdsLimits.RDA_HEADLINE_MAX_COUNT} headlines allowed"
            ))

        for i, headline in enumerate(rda.headlines):
            if len(headline) > GoogleAdsLimits.RDA_HEADLINE_MAX:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RDA", name, f"Headline {i+1}",
                    f"Exceeds {GoogleAdsLimits.RDA_HEADLINE_MAX} character limit ({len(headline)} chars)",
                    value=headline
                ))
            if headline:
                cls._validate_text_quality(headline, "RDA", name, f"Headline {i+1}", result)

        # Long headline validation
        if rda.action == "Add" and not rda.long_headline:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RDA", name, "long_headline",
                "Long headline is required for new ads"
            ))

        if rda.long_headline and len(rda.long_headline) > GoogleAdsLimits.RDA_LONG_HEADLINE_MAX:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RDA", name, "long_headline",
                f"Exceeds {GoogleAdsLimits.RDA_LONG_HEADLINE_MAX} character limit ({len(rda.long_headline)} chars)",
                value=rda.long_headline
            ))

        # Description validation
        desc_count = len(rda.descriptions)
        if rda.action == "Add" and desc_count < GoogleAdsLimits.RDA_DESCRIPTION_MIN_COUNT:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RDA", name, "descriptions",
                f"At least {GoogleAdsLimits.RDA_DESCRIPTION_MIN_COUNT} description required"
            ))

        if desc_count > GoogleAdsLimits.RDA_DESCRIPTION_MAX_COUNT:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RDA", name, "descriptions",
                f"Maximum {GoogleAdsLimits.RDA_DESCRIPTION_MAX_COUNT} descriptions allowed"
            ))

        for i, desc in enumerate(rda.descriptions):
            if len(desc) > GoogleAdsLimits.RDA_DESCRIPTION_MAX:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RDA", name, f"Description {i+1}",
                    f"Exceeds {GoogleAdsLimits.RDA_DESCRIPTION_MAX} character limit ({len(desc)} chars)",
                    value=desc
                ))
            if desc:
                cls._validate_text_quality(desc, "RDA", name, f"Description {i+1}", result)

        # Business name validation
        if rda.action == "Add" and not rda.business_name:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RDA", name, "business_name",
                "Business name is required for new ads"
            ))

        if rda.business_name and len(rda.business_name) > GoogleAdsLimits.RDA_BUSINESS_NAME_MAX:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RDA", name, "business_name",
                f"Exceeds {GoogleAdsLimits.RDA_BUSINESS_NAME_MAX} character limit ({len(rda.business_name)} chars)",
                value=rda.business_name
            ))

        # Image validation for new ads
        if rda.action == "Add":
            if not rda.image_id:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RDA", name, "image_id",
                    "Marketing image (landscape) is required for new ads"
                ))
            if not rda.square_image_id:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RDA", name, "square_image_id",
                    "Square marketing image is required for new ads"
                ))

        # Final URL validation
        if rda.action == "Add":
            if not rda.final_url:
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RDA", name, "final_url",
                    "Final URL is required for new ads"
                ))
            elif not cls.URL_PATTERN.match(rda.final_url):
                result.add(ValidationIssue(
                    ValidationSeverity.ERROR, "RDA", name, "final_url",
                    "Invalid URL format",
                    value=rda.final_url
                ))

        # Edit/Remove requires ID
        if rda.action in ("Edit", "Remove") and not rda.ad_id:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "RDA", name, "ad_id",
                f"Ad ID is required for {rda.action} action"
            ))

        return result

    @classmethod
    def validate_negative_keyword(cls, nk: 'NegativeKeyword') -> ValidationResult:
        """Validate a negative keyword"""
        result = ValidationResult()
        name = f"{nk.campaign}/{nk.ad_group}"

        # Required fields
        if not nk.campaign:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Negative Keyword", nk.keyword or "(empty)",
                "campaign", "Campaign name is required"
            ))

        if nk.level == "Ad group" and not nk.ad_group:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Negative Keyword", nk.keyword or "(empty)",
                "ad_group", "Ad group name is required for ad group level negative keywords"
            ))

        if not nk.keyword:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Negative Keyword", "(empty)",
                "keyword", "Keyword is required"
            ))
            return result

        # Keyword length
        if len(nk.keyword) > GoogleAdsLimits.NEGATIVE_KEYWORD_MAX:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Negative Keyword", nk.keyword,
                "keyword", f"Exceeds {GoogleAdsLimits.NEGATIVE_KEYWORD_MAX} character limit",
                value=nk.keyword
            ))

        # Match type validation
        if nk.match_type not in GoogleAdsLimits.VALID_MATCH_TYPES:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Negative Keyword", nk.keyword,
                "match_type", f"Invalid match type '{nk.match_type}'",
                suggestion=f"Use one of: {', '.join(GoogleAdsLimits.VALID_MATCH_TYPES)}"
            ))

        # Level validation
        if nk.level not in ("Ad group", "Campaign"):
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Negative Keyword", nk.keyword,
                "level", f"Invalid level '{nk.level}'",
                suggestion="Use 'Ad group' or 'Campaign'"
            ))

        # Edit/Remove requires ID
        if nk.action in ("Edit", "Remove") and not nk.keyword_id:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Negative Keyword", nk.keyword,
                "keyword_id", f"Keyword ID is required for {nk.action} action"
            ))

        return result

    @classmethod
    def validate_positive_keyword(cls, pk: 'PositiveKeyword') -> ValidationResult:
        """Validate a positive keyword"""
        result = ValidationResult()
        name = f"{pk.campaign}/{pk.ad_group}"

        # Required fields
        if not pk.campaign:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Keyword", pk.keyword or "(empty)",
                "campaign", "Campaign name is required"
            ))

        if not pk.ad_group:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Keyword", pk.keyword or "(empty)",
                "ad_group", "Ad group name is required"
            ))

        if not pk.keyword:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Keyword", "(empty)",
                "keyword", "Keyword is required"
            ))
            return result

        # Keyword length
        if len(pk.keyword) > GoogleAdsLimits.NEGATIVE_KEYWORD_MAX:  # Same 80 char limit
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Keyword", pk.keyword,
                "keyword", f"Exceeds 80 character limit",
                value=pk.keyword
            ))

        # Match type validation
        if pk.match_type not in GoogleAdsLimits.VALID_MATCH_TYPES:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Keyword", pk.keyword,
                "match_type", f"Invalid match type '{pk.match_type}'",
                suggestion=f"Use one of: {', '.join(GoogleAdsLimits.VALID_MATCH_TYPES)}"
            ))

        # Edit/Remove requires ID
        if pk.action in ("Edit", "Remove") and not pk.keyword_id:
            result.add(ValidationIssue(
                ValidationSeverity.ERROR, "Keyword", pk.keyword,
                "keyword_id", f"Keyword ID is required for {pk.action} action"
            ))

        return result


class GoogleAdsBulkGenerator:
    """Generates Google Ads bulk upload CSV files"""

    # CSV Headers for each type
    CAMPAIGN_HEADERS = [
        "Row Type", "Action", "Campaign status", "Campaign ID", "Campaign",
        "Campaign type", "Networks", "Budget", "Delivery method", "Budget type",
        "Bid strategy type", "Bid strategy", "Campaign start date", "Campaign end date",
        "Language", "Location", "Exclusion", "Devices", "Label", "Target CPA",
        "Target ROAS", "Display URL option", "Website description",
        "Target Impression Share", "Max CPC Bid Limit for Target IS",
        "Location Goal for Target IS", "Tracking template", "Final URL suffix",
        "Custom parameter", "Inventory type", "Campaign subtype", "Video ad formats",
        "EU political ads"
    ]

    AD_GROUP_HEADERS = [
        "Row Type", "Action", "Ad group status", "Campaign ID", "Campaign",
        "Ad group ID", "Ad group", "Ad group type", "Ad rotation", "Default max. CPC",
        "CPC%", "Max. CPM", "Max. CPV", "Target CPA", "Target CPM", "Target CPV",
        "Label", "Tracking template", "Final URL suffix", "Custom parameter", "Target ROAS"
    ]

    RSA_HEADERS = [
        "Row Type", "Action", "Ad status", "Campaign ID", "Campaign",
        "Ad group ID", "Ad group", "Ad ID", "Ad type", "Label",
        "Headline 1", "Headline 2", "Headline 3", "Headline 4", "Headline 5",
        "Headline 6", "Headline 7", "Headline 8", "Headline 9", "Headline 10",
        "Headline 11", "Headline 12", "Headline 13", "Headline 14", "Headline 15",
        "Description 1", "Description 2", "Description 3", "Description 4",
        "Headline 1 position", "Headline 2 position", "Headline 3 position",
        "Headline 4 position", "Headline 5 position", "Headline 6 position",
        "Headline 7 position", "Headline 8 position", "Headline 9 position",
        "Headline 10 position", "Headline 11 position", "Headline 12 position",
        "Headline 13 position", "Headline 14 position", "Headline 15 position",
        "Description 1 position", "Description 2 position", "Description 3 position",
        "Description 4 position", "Path 1", "Path 2", "Final URL", "Mobile final URL",
        "Tracking template", "Final URL suffix", "Custom parameter"
    ]

    RDA_HEADERS = [
        "Row Type", "Action", "Ad status", "Customer ID", "Campaign ID", "Campaign",
        "Ad group ID", "Ad group", "Ad ID", "Ad type", "Label", "Headline",
        "Headline 2", "Headline 3", "Headline 4", "Headline 5", "Long headline",
        "Description", "Description 2", "Description 3", "Description 4", "Description 5",
        "Image ID", "Square image ID", "Logo ID", "Landscape logo ID", "Video ID",
        "Business name", "Call to action text", "Accent color", "Main color",
        "Allow flexible color", "Ad format preference", "Promotion text", "Price prefix",
        "Final URL", "Mobile final URL", "Tracking template", "Final URL suffix",
        "Custom parameter"
    ]

    NEGATIVE_KW_HEADERS = [
        "Row Type", "Action", "Keyword status", "Level", "Campaign ID", "Campaign",
        "Ad group ID", "Ad group", "Keyword ID", "Negative keyword", "Type"
    ]

    def __init__(self, output_dir: str = ".", validate: bool = True):
        self.output_dir = output_dir
        self.validate_on_add = validate
        self.campaigns: list[Campaign] = []
        self.ad_groups: list[AdGroup] = []
        self.rsa_ads: list[ResponsiveSearchAd] = []
        self.rda_ads: list[ResponsiveDisplayAd] = []
        self.negative_keywords: list[NegativeKeyword] = []
        self.positive_keywords: list[PositiveKeyword] = []
        self._validation_result = ValidationResult()

    def add_campaign(self, campaign: Campaign) -> ValidationResult:
        """Add a campaign to the bulk upload"""
        self.campaigns.append(campaign)
        if self.validate_on_add:
            result = GoogleAdsValidator.validate_campaign(campaign)
            self._validation_result.merge(result)
            return result
        return ValidationResult()

    def add_ad_group(self, ad_group: AdGroup) -> ValidationResult:
        """Add an ad group to the bulk upload"""
        self.ad_groups.append(ad_group)
        if self.validate_on_add:
            result = GoogleAdsValidator.validate_ad_group(ad_group)
            self._validation_result.merge(result)
            return result
        return ValidationResult()

    def add_responsive_search_ad(self, rsa: ResponsiveSearchAd) -> ValidationResult:
        """Add a responsive search ad to the bulk upload"""
        self.rsa_ads.append(rsa)
        if self.validate_on_add:
            result = GoogleAdsValidator.validate_responsive_search_ad(rsa)
            self._validation_result.merge(result)
            return result
        return ValidationResult()

    def add_responsive_display_ad(self, rda: ResponsiveDisplayAd) -> ValidationResult:
        """Add a responsive display ad to the bulk upload"""
        self.rda_ads.append(rda)
        if self.validate_on_add:
            result = GoogleAdsValidator.validate_responsive_display_ad(rda)
            self._validation_result.merge(result)
            return result
        return ValidationResult()

    def add_negative_keyword(self, nk: NegativeKeyword) -> ValidationResult:
        """Add a negative keyword to the bulk upload"""
        self.negative_keywords.append(nk)
        if self.validate_on_add:
            result = GoogleAdsValidator.validate_negative_keyword(nk)
            self._validation_result.merge(result)
            return result
        return ValidationResult()

    def add_positive_keyword(self, pk: PositiveKeyword) -> ValidationResult:
        """Add a positive keyword to the bulk upload"""
        self.positive_keywords.append(pk)
        if self.validate_on_add:
            result = GoogleAdsValidator.validate_positive_keyword(pk)
            self._validation_result.merge(result)
            return result
        return ValidationResult()

    def validate_all(self) -> ValidationResult:
        """Validate all entities and return combined result"""
        result = ValidationResult()

        for campaign in self.campaigns:
            result.merge(GoogleAdsValidator.validate_campaign(campaign))

        for ad_group in self.ad_groups:
            result.merge(GoogleAdsValidator.validate_ad_group(ad_group))

        for rsa in self.rsa_ads:
            result.merge(GoogleAdsValidator.validate_responsive_search_ad(rsa))

        for rda in self.rda_ads:
            result.merge(GoogleAdsValidator.validate_responsive_display_ad(rda))

        for nk in self.negative_keywords:
            result.merge(GoogleAdsValidator.validate_negative_keyword(nk))

        for pk in self.positive_keywords:
            result.merge(GoogleAdsValidator.validate_positive_keyword(pk))

        return result

    @property
    def validation_result(self) -> ValidationResult:
        """Get the accumulated validation result"""
        return self._validation_result

    def _campaign_to_row(self, c: Campaign) -> list:
        """Convert campaign to CSV row"""
        row = [""] * len(self.CAMPAIGN_HEADERS)
        row[0] = "Campaign"
        row[1] = c.action
        row[2] = c.status
        row[3] = c.campaign_id or ""
        row[4] = c.name
        row[5] = c.campaign_type
        row[6] = c.networks or ""
        row[7] = c.budget or ""
        row[10] = c.bid_strategy_type or ""
        row[12] = c.start_date or ""
        row[13] = c.end_date or ""
        row[14] = c.language or ""
        row[15] = c.location or ""
        row[19] = c.target_cpa or ""
        row[20] = c.target_roas or ""
        return row

    def _ad_group_to_row(self, ag: AdGroup) -> list:
        """Convert ad group to CSV row"""
        row = [""] * len(self.AD_GROUP_HEADERS)
        row[0] = "Ad group"
        row[1] = ag.action
        row[2] = ag.status
        row[3] = ag.campaign_id or ""
        row[4] = ag.campaign
        row[5] = ag.ad_group_id or ""
        row[6] = ag.name
        row[7] = ag.ad_group_type
        row[9] = ag.default_max_cpc or ""
        row[13] = ag.target_cpa or ""
        return row

    def _rsa_to_row(self, rsa: ResponsiveSearchAd) -> list:
        """Convert responsive search ad to CSV row"""
        row = [""] * len(self.RSA_HEADERS)
        row[0] = "Ad"
        row[1] = rsa.action
        row[2] = rsa.status
        row[3] = rsa.campaign_id or ""
        row[4] = rsa.campaign
        row[5] = rsa.ad_group_id or ""
        row[6] = rsa.ad_group
        row[7] = rsa.ad_id or ""
        row[8] = "Responsive search ad"

        # Headlines (positions 10-24)
        for i, headline in enumerate(rsa.headlines[:15]):
            row[10 + i] = headline

        # Descriptions (positions 25-28)
        for i, desc in enumerate(rsa.descriptions[:4]):
            row[25 + i] = desc

        # Headline positions (positions 29-43)
        for i, pos in enumerate(rsa.headline_positions[:15]):
            if pos:
                row[29 + i] = str(pos)

        # Description positions (positions 44-47)
        for i, pos in enumerate(rsa.description_positions[:4]):
            if pos:
                row[44 + i] = str(pos)

        row[48] = rsa.path1 or ""
        row[49] = rsa.path2 or ""
        row[50] = rsa.final_url
        return row

    def _rda_to_row(self, rda: ResponsiveDisplayAd) -> list:
        """Convert responsive display ad to CSV row"""
        row = [""] * len(self.RDA_HEADERS)
        row[0] = "Ad"
        row[1] = rda.action
        row[2] = rda.status
        row[4] = rda.campaign_id or ""
        row[5] = rda.campaign
        row[6] = rda.ad_group_id or ""
        row[7] = rda.ad_group
        row[8] = rda.ad_id or ""
        row[9] = "Responsive display ad"

        # Headlines (positions 11-15)
        for i, headline in enumerate(rda.headlines[:5]):
            row[11 + i] = headline

        row[16] = rda.long_headline

        # Descriptions (positions 17-21)
        for i, desc in enumerate(rda.descriptions[:5]):
            row[17 + i] = desc

        row[22] = rda.image_id or ""
        row[23] = rda.square_image_id or ""
        row[24] = rda.logo_id or ""
        row[26] = rda.video_id or ""
        row[27] = rda.business_name
        row[28] = rda.call_to_action or ""
        row[34] = rda.final_url
        return row

    def _negative_kw_to_row(self, nk: NegativeKeyword) -> list:
        """Convert negative keyword to CSV row"""
        row = [""] * len(self.NEGATIVE_KW_HEADERS)
        row[0] = "Negative keyword"
        row[1] = nk.action
        row[2] = nk.status
        row[3] = nk.level
        row[4] = nk.campaign_id or ""
        row[5] = nk.campaign
        row[6] = nk.ad_group_id or ""
        row[7] = nk.ad_group
        row[8] = nk.keyword_id or ""
        row[9] = nk.keyword
        row[10] = nk.match_type
        return row

    POSITIVE_KW_HEADERS = [
        "Row Type", "Action", "Keyword status", "Campaign ID", "Campaign",
        "Ad group ID", "Ad group", "Keyword ID", "Keyword", "Type", "Max CPC"
    ]

    def _positive_kw_to_row(self, pk: PositiveKeyword) -> list:
        """Convert positive keyword to CSV row"""
        row = [""] * len(self.POSITIVE_KW_HEADERS)
        row[0] = "Keyword"
        row[1] = pk.action
        row[2] = pk.status
        row[3] = pk.campaign_id or ""
        row[4] = pk.campaign
        row[5] = pk.ad_group_id or ""
        row[6] = pk.ad_group
        row[7] = pk.keyword_id or ""
        row[8] = pk.keyword
        row[9] = pk.match_type
        row[10] = pk.max_cpc or ""
        return row

    def generate_positive_keywords_csv(self, filename: str = "positive_keywords_upload.csv") -> str:
        """Generate positive keywords CSV file"""
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(self.POSITIVE_KW_HEADERS)
            for pk in self.positive_keywords:
                writer.writerow(self._positive_kw_to_row(pk))
        return filepath

    def generate_campaigns_csv(self, filename: str = "campaigns_upload.csv") -> str:
        """Generate campaigns CSV file"""
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(self.CAMPAIGN_HEADERS)
            for campaign in self.campaigns:
                writer.writerow(self._campaign_to_row(campaign))
        return filepath

    def generate_ad_groups_csv(self, filename: str = "ad_groups_upload.csv") -> str:
        """Generate ad groups CSV file"""
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(self.AD_GROUP_HEADERS)
            for ad_group in self.ad_groups:
                writer.writerow(self._ad_group_to_row(ad_group))
        return filepath

    def generate_rsa_csv(self, filename: str = "responsive_search_ads_upload.csv") -> str:
        """Generate responsive search ads CSV file"""
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            # Add the standard Google Ads comments
            writer.writerow(["# Assets can be shown in any order, so make sure that they make sense individually or in combination, and don't violate our policies or local law."])
            writer.writerow(["# IMPORTANT: For each responsive search ad, provide at least 5 distinct headlines that do not repeat the same or similar phrases. Providing redundant headlines will restrict our ability to generate combinations."])
            writer.writerow(self.RSA_HEADERS)
            for rsa in self.rsa_ads:
                writer.writerow(self._rsa_to_row(rsa))
        return filepath

    def generate_rda_csv(self, filename: str = "responsive_display_ads_upload.csv") -> str:
        """Generate responsive display ads CSV file"""
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["# Assets can be shown in any order, so make sure that they make sense individually or in combination, and don't violate our policies or local law."])
            writer.writerow(self.RDA_HEADERS)
            for rda in self.rda_ads:
                writer.writerow(self._rda_to_row(rda))
        return filepath

    def generate_negative_keywords_csv(self, filename: str = "negative_keywords_upload.csv") -> str:
        """Generate negative keywords CSV file"""
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(self.NEGATIVE_KW_HEADERS)
            for nk in self.negative_keywords:
                writer.writerow(self._negative_kw_to_row(nk))
        return filepath

    def generate_all(self, prefix: str = "", combined: bool = True) -> dict:
        """
        Generate CSV files for all entities.

        Args:
            prefix: Optional prefix for filenames
            combined: If True (default), generate a single combined CSV file.
                      If False, generate separate files for each entity type.

        Returns:
            Dict with paths to generated files
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        prefix = f"{prefix}_" if prefix else f"bulk_{timestamp}_"

        generated = {}

        if combined:
            # Generate single combined file (PREFERRED)
            generated['combined'] = self.generate_combined_csv(f"{prefix}bulk_upload.csv")
        else:
            # Generate separate files (legacy behavior)
            if self.campaigns:
                generated['campaigns'] = self.generate_campaigns_csv(f"{prefix}campaigns.csv")
            if self.ad_groups:
                generated['ad_groups'] = self.generate_ad_groups_csv(f"{prefix}ad_groups.csv")
            if self.rsa_ads:
                generated['rsa'] = self.generate_rsa_csv(f"{prefix}responsive_search_ads.csv")
            if self.rda_ads:
                generated['rda'] = self.generate_rda_csv(f"{prefix}responsive_display_ads.csv")
            if self.positive_keywords:
                generated['positive_keywords'] = self.generate_positive_keywords_csv(f"{prefix}positive_keywords.csv")
            if self.negative_keywords:
                generated['negative_keywords'] = self.generate_negative_keywords_csv(f"{prefix}negative_keywords.csv")

        return generated

    def generate_combined_csv(self, filename: str = "bulk_upload.csv") -> str:
        """
        Generate a single combined CSV file with all entity types.

        Google Ads Editor can import a single file containing multiple entity types.
        The 'Row Type' column tells Google Ads what each row represents.

        This is the PREFERRED output method - one file to upload instead of many.
        """
        filepath = os.path.join(self.output_dir, filename)

        # Build the combined header - union of all headers
        # Google Ads Editor uses Row Type to determine which columns apply
        combined_headers = self._build_combined_headers()

        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)

            # Write comments for RSAs if we have any
            if self.rsa_ads:
                writer.writerow(["# Assets can be shown in any order, so make sure that they make sense individually or in combination, and don't violate our policies or local law."])
                writer.writerow(["# IMPORTANT: For each responsive search ad, provide at least 5 distinct headlines that do not repeat the same or similar phrases."])

            writer.writerow(combined_headers)

            # Write all entities in order: Campaigns -> Ad Groups -> Ads -> Keywords
            for campaign in self.campaigns:
                writer.writerow(self._entity_to_combined_row(campaign, 'campaign', combined_headers))

            for ad_group in self.ad_groups:
                writer.writerow(self._entity_to_combined_row(ad_group, 'ad_group', combined_headers))

            for rsa in self.rsa_ads:
                writer.writerow(self._entity_to_combined_row(rsa, 'rsa', combined_headers))

            for rda in self.rda_ads:
                writer.writerow(self._entity_to_combined_row(rda, 'rda', combined_headers))

            for pk in self.positive_keywords:
                writer.writerow(self._entity_to_combined_row(pk, 'positive_keyword', combined_headers))

            for nk in self.negative_keywords:
                writer.writerow(self._entity_to_combined_row(nk, 'negative_keyword', combined_headers))

        return filepath

    def _build_combined_headers(self) -> list:
        """Build a combined header row that covers all entity types we're outputting."""
        # Start with common columns
        headers = ["Row Type", "Action"]

        # Add status columns (different names per entity type, but we'll normalize)
        headers.extend(["Campaign status", "Ad group status", "Ad status", "Keyword status"])

        # Campaign and Ad Group identifiers
        headers.extend(["Campaign ID", "Campaign", "Ad group ID", "Ad group"])

        # Campaign-specific
        headers.extend(["Campaign type", "Networks", "Budget", "Bid strategy type"])

        # Ad Group specific
        headers.extend(["Ad group type", "Default max. CPC"])

        # Ad specific
        headers.extend(["Ad ID", "Ad type"])

        # RSA Headlines
        for i in range(1, 16):
            headers.append(f"Headline {i}")

        # RSA Descriptions
        for i in range(1, 5):
            headers.append(f"Description {i}")

        # RSA Headline positions
        for i in range(1, 16):
            headers.append(f"Headline {i} position")

        # RSA Description positions
        for i in range(1, 5):
            headers.append(f"Description {i} position")

        # Paths and URLs
        headers.extend(["Path 1", "Path 2", "Final URL", "Mobile final URL"])

        # RDA specific
        headers.extend(["Long headline", "Business name", "Image ID", "Square image ID"])

        # Negative keyword specific
        headers.extend(["Level", "Keyword ID", "Negative keyword", "Type"])

        # Positive keyword specific (reuse Type for match type)
        headers.extend(["Keyword", "Max CPC"])

        return headers

    def _entity_to_combined_row(self, entity, entity_type: str, headers: list) -> list:
        """Convert any entity to a row matching the combined headers."""
        row = [""] * len(headers)

        def set_col(name: str, value):
            if name in headers and value:
                row[headers.index(name)] = str(value)

        if entity_type == 'campaign':
            set_col("Row Type", "Campaign")
            set_col("Action", entity.action)
            set_col("Campaign status", entity.status)
            set_col("Campaign ID", entity.campaign_id)
            set_col("Campaign", entity.name)
            set_col("Campaign type", entity.campaign_type)
            set_col("Networks", entity.networks)
            set_col("Budget", entity.budget)
            set_col("Bid strategy type", entity.bid_strategy_type)

        elif entity_type == 'ad_group':
            set_col("Row Type", "Ad group")
            set_col("Action", entity.action)
            set_col("Ad group status", entity.status)
            set_col("Campaign ID", entity.campaign_id)
            set_col("Campaign", entity.campaign)
            set_col("Ad group ID", entity.ad_group_id)
            set_col("Ad group", entity.name)
            set_col("Ad group type", entity.ad_group_type)
            set_col("Default max. CPC", entity.default_max_cpc)

        elif entity_type == 'rsa':
            set_col("Row Type", "Ad")
            set_col("Action", entity.action)
            set_col("Ad status", entity.status)
            set_col("Campaign ID", entity.campaign_id)
            set_col("Campaign", entity.campaign)
            set_col("Ad group ID", entity.ad_group_id)
            set_col("Ad group", entity.ad_group)
            set_col("Ad ID", entity.ad_id)
            set_col("Ad type", "Responsive search ad")

            for i, headline in enumerate(entity.headlines[:15], 1):
                set_col(f"Headline {i}", headline)

            for i, desc in enumerate(entity.descriptions[:4], 1):
                set_col(f"Description {i}", desc)

            for i, pos in enumerate(entity.headline_positions[:15], 1):
                if pos:
                    set_col(f"Headline {i} position", pos)

            for i, pos in enumerate(entity.description_positions[:4], 1):
                if pos:
                    set_col(f"Description {i} position", pos)

            set_col("Path 1", entity.path1)
            set_col("Path 2", entity.path2)
            set_col("Final URL", entity.final_url)

        elif entity_type == 'rda':
            set_col("Row Type", "Ad")
            set_col("Action", entity.action)
            set_col("Ad status", entity.status)
            set_col("Campaign ID", entity.campaign_id)
            set_col("Campaign", entity.campaign)
            set_col("Ad group ID", entity.ad_group_id)
            set_col("Ad group", entity.ad_group)
            set_col("Ad ID", entity.ad_id)
            set_col("Ad type", "Responsive display ad")

            for i, headline in enumerate(entity.headlines[:5], 1):
                set_col(f"Headline {i}", headline)

            for i, desc in enumerate(entity.descriptions[:5], 1):
                set_col(f"Description {i}", desc)

            set_col("Long headline", entity.long_headline)
            set_col("Business name", entity.business_name)
            set_col("Image ID", entity.image_id)
            set_col("Square image ID", entity.square_image_id)
            set_col("Final URL", entity.final_url)

        elif entity_type == 'positive_keyword':
            set_col("Row Type", "Keyword")
            set_col("Action", entity.action)
            set_col("Keyword status", entity.status)
            set_col("Campaign ID", entity.campaign_id)
            set_col("Campaign", entity.campaign)
            set_col("Ad group ID", entity.ad_group_id)
            set_col("Ad group", entity.ad_group)
            set_col("Keyword ID", entity.keyword_id)
            set_col("Keyword", entity.keyword)
            set_col("Type", entity.match_type)
            set_col("Max CPC", entity.max_cpc)

        elif entity_type == 'negative_keyword':
            set_col("Row Type", "Negative keyword")
            set_col("Action", entity.action)
            set_col("Keyword status", entity.status)
            set_col("Level", entity.level)
            set_col("Campaign ID", entity.campaign_id)
            set_col("Campaign", entity.campaign)
            set_col("Ad group ID", entity.ad_group_id)
            set_col("Ad group", entity.ad_group)
            set_col("Keyword ID", entity.keyword_id)
            set_col("Negative keyword", entity.keyword)
            set_col("Type", entity.match_type)

        return row

    def clear(self):
        """Clear all stored data"""
        self.campaigns.clear()
        self.ad_groups.clear()
        self.rsa_ads.clear()
        self.rda_ads.clear()
        self.positive_keywords.clear()
        self.negative_keywords.clear()
        self._validation_result = ValidationResult()

    def load_from_instructions(self, instructions: dict):
        """
        Load bulk upload data from a structured instructions dictionary.

        Expected format:
        {
            "campaigns": [...],
            "ad_groups": [...],
            "responsive_search_ads": [...],
            "responsive_display_ads": [...],
            "negative_keywords": [...]
        }
        """
        # Load campaigns
        for c in instructions.get("campaigns", []):
            self.add_campaign(Campaign(**c))

        # Load ad groups
        for ag in instructions.get("ad_groups", []):
            self.add_ad_group(AdGroup(**ag))

        # Load RSAs
        for rsa in instructions.get("responsive_search_ads", []):
            self.add_responsive_search_ad(ResponsiveSearchAd(**rsa))

        # Load RDAs
        for rda in instructions.get("responsive_display_ads", []):
            self.add_responsive_display_ad(ResponsiveDisplayAd(**rda))

        # Load positive keywords
        for pk in instructions.get("positive_keywords", []):
            self.add_positive_keyword(PositiveKeyword(**pk))

        # Load negative keywords
        for nk in instructions.get("negative_keywords", []):
            self.add_negative_keyword(NegativeKeyword(**nk))


def parse_instructions_file(filepath: str) -> dict:
    """Parse a JSON instructions file"""
    with open(filepath, 'r') as f:
        return json.load(f)


# Example usage and CLI interface
if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        description="Generate Google Ads bulk upload CSV files with validation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate example instructions file
  python google_ads_bulk_generator.py --example

  # Generate CSVs from instructions (with validation)
  python google_ads_bulk_generator.py -i instructions.json -o ./output

  # Validate only (don't generate files)
  python google_ads_bulk_generator.py -i instructions.json --validate-only

  # Generate CSVs, ignoring validation errors
  python google_ads_bulk_generator.py -i instructions.json --no-validate

  # Strict mode: fail on warnings too
  python google_ads_bulk_generator.py -i instructions.json --strict
"""
    )
    parser.add_argument("--input", "-i", help="JSON instructions file path")
    parser.add_argument("--output", "-o", default=".", help="Output directory for CSV files")
    parser.add_argument("--prefix", "-p", default="", help="Prefix for output filenames")
    parser.add_argument("--example", action="store_true", help="Generate example instructions file")
    parser.add_argument("--validate-only", action="store_true",
                        help="Only validate, don't generate CSV files")
    parser.add_argument("--no-validate", action="store_true",
                        help="Skip validation and generate files anyway")
    parser.add_argument("--strict", action="store_true",
                        help="Treat warnings as errors (fail on any issue)")
    parser.add_argument("--quiet", "-q", action="store_true",
                        help="Only show errors, suppress warnings")

    args = parser.parse_args()

    if args.example:
        # Generate example instructions file with validation issues for testing
        example = {
            "campaigns": [
                {
                    "name": "Summer Sale Campaign",
                    "action": "Add",
                    "status": "Enabled",
                    "campaign_type": "Search",
                    "budget": "50.00",
                    "bid_strategy_type": "Maximize clicks",
                    "language": "en",
                    "location": "United States"
                }
            ],
            "ad_groups": [
                {
                    "campaign": "Summer Sale Campaign",
                    "name": "Running Shoes",
                    "action": "Add",
                    "status": "Enabled",
                    "ad_group_type": "Standard",
                    "default_max_cpc": "2.50"
                }
            ],
            "responsive_search_ads": [
                {
                    "campaign": "Summer Sale Campaign",
                    "ad_group": "Running Shoes",
                    "headlines": [
                        "Best Running Shoes",
                        "Shop Summer Sale",
                        "Free Shipping Available",
                        "Top Rated Footwear",
                        "Limited Time Offer"
                    ],
                    "descriptions": [
                        "Discover our collection of premium running shoes. Shop now and save big!",
                        "Free shipping on orders over $50. Find your perfect fit today."
                    ],
                    "final_url": "https://example.com/running-shoes",
                    "path1": "shoes",
                    "path2": "running"
                }
            ],
            "negative_keywords": [
                {
                    "campaign": "Summer Sale Campaign",
                    "ad_group": "Running Shoes",
                    "keyword": "free",
                    "match_type": "Exact match"
                },
                {
                    "campaign": "Summer Sale Campaign",
                    "ad_group": "Running Shoes",
                    "keyword": "cheap",
                    "match_type": "Phrase match"
                }
            ]
        }

        example_path = os.path.join(args.output, "example_instructions.json")
        with open(example_path, 'w') as f:
            json.dump(example, f, indent=2)
        print(f"Example instructions file created: {example_path}")

        # Also create a file with validation errors for testing
        bad_example = {
            "campaigns": [
                {
                    "name": "A" * 150,  # Too long
                    "action": "Add",
                    "status": "Enabled",
                    "campaign_type": "Search",
                    "budget": "-10"  # Invalid budget
                }
            ],
            "responsive_search_ads": [
                {
                    "campaign": "Test Campaign",
                    "ad_group": "Test Ad Group",
                    "headlines": [
                        "This headline is way too long and will definitely exceed the thirty character limit",
                        "HEADLINE ALL CAPS!!!",
                        "Valid Headline"
                    ],
                    "descriptions": [
                        "Only one description"  # Need at least 2
                    ],
                    "final_url": "not-a-valid-url"
                }
            ]
        }

        bad_example_path = os.path.join(args.output, "example_with_errors.json")
        with open(bad_example_path, 'w') as f:
            json.dump(bad_example, f, indent=2)
        print(f"Example with validation errors created: {bad_example_path}")

    elif args.input:
        # Load and process instructions
        instructions = parse_instructions_file(args.input)
        generator = GoogleAdsBulkGenerator(
            output_dir=args.output,
            validate=not args.no_validate
        )
        generator.load_from_instructions(instructions)

        # Get validation results
        validation = generator.validation_result

        # Display validation results
        if validation.issues:
            if args.quiet:
                # Only show errors
                for issue in validation.errors:
                    print(issue)
            else:
                print(validation)
            print()

        # Determine if we should proceed
        should_fail = validation.has_errors or (args.strict and validation.has_warnings)

        if args.validate_only:
            # Validation-only mode
            if not validation.issues:
                print("Validation passed! No issues found.")
                sys.exit(0)
            else:
                sys.exit(1 if should_fail else 0)

        if should_fail and not args.no_validate:
            print("Validation failed. Use --no-validate to generate files anyway.")
            sys.exit(1)

        # Generate files
        generated = generator.generate_all(prefix=args.prefix)

        if generated:
            print("Generated files:")
            for file_type, filepath in generated.items():
                print(f"  {file_type}: {filepath}")

            if validation.has_warnings and not args.quiet:
                print("\nNote: Files generated with warnings. Review before uploading.")
        else:
            print("No entities to generate.")

    else:
        parser.print_help()
