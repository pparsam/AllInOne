"""
Risk Assessment Engine for Salesforce Health Check

Analyzes detected changes and assigns risk levels based on:
- Impact on data integrity
- User experience disruption
- Integration breaking potential
- Testing complexity
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class RiskAssessmentEngine:
    """Engine for assessing risk levels of Salesforce object changes"""
    
    # Risk level definitions
    RISK_LEVELS = {
        'low': {
            'score': 1,
            'color': '#28a745',  # Green
            'description': 'Minimal impact, cosmetic changes'
        },
        'moderate': {
            'score': 2,
            'color': '#ffc107',  # Yellow/Orange
            'description': 'Some impact, requires testing'
        },
        'high': {
            'score': 3,
            'color': '#dc3545',  # Red
            'description': 'High impact, potential breaking changes'
        }
    }
    
    # Risk rules for different change types
    RISK_RULES = {
        # Field changes (highest impact)
        'field_removed': 'high',
        'field_requirement_changed': 'high',  # Can break existing data
        'field_added': 'moderate',  # New required fields are high risk
        'field_label_changed': 'low',
        'field_type_changed': 'high',
        
        # Layout changes (moderate impact)
        'layout_removed': 'high',
        'layout_added': 'moderate',
        'layout_modified': 'moderate',
        'layout_section_changed': 'moderate',
        
        # FlexiPage changes (moderate impact)
        'flexipage_removed': 'high',
        'flexipage_added': 'moderate',
        'flexipage_modified': 'moderate',
        'flexipage_component_added': 'moderate',
        'flexipage_component_removed': 'moderate',
        
        # CompactLayout changes (low-moderate impact)
        'compact_layout_added': 'low',
        'compact_layout_removed': 'moderate',
        'compact_layout_modified': 'low',
        
        # Object-level changes (high impact)
        'object_deleted': 'high',
        'object_created': 'moderate',
        'object_renamed': 'high',
        
        # Permission changes (high impact)
        'permission_removed': 'high',
        'permission_added': 'moderate',
        'permission_modified': 'moderate'
    }
    
    def __init__(self):
        """Initialize the risk assessment engine"""
        self.assessment_history = []
    
    def assess_changes(self, changes: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assess risk levels for detected changes
        
        Args:
            changes: Dictionary containing detected changes from metadata comparison
            
        Returns:
            Enhanced changes dictionary with risk assessments and recommendations
        """
        logger.info(f"Assessing risks for {len(changes.get('changes_detected', []))} changes")
        
        assessed_changes = changes.copy()
        assessed_changes['risk_assessment'] = {
            'timestamp': datetime.now().isoformat(),
            'total_risk_score': 0,
            'risk_distribution': {'low': 0, 'moderate': 0, 'high': 0},
            'recommendations': [],
            'test_scenarios': []
        }
        
        # Assess each change
        for change in assessed_changes['changes_detected']:
            self._assess_individual_change(change)
            
            # Update risk distribution
            risk_level = change['risk_level']
            assessed_changes['risk_assessment']['risk_distribution'][risk_level] += 1
            assessed_changes['risk_assessment']['total_risk_score'] += self.RISK_LEVELS[risk_level]['score']
        
        # Generate recommendations
        assessed_changes['risk_assessment']['recommendations'] = self._generate_recommendations(
            assessed_changes['changes_detected']
        )
        
        # Generate test scenarios
        assessed_changes['risk_assessment']['test_scenarios'] = self._generate_test_scenarios(
            assessed_changes['changes_detected']
        )
        
        # Calculate overall risk level
        assessed_changes['risk_assessment']['overall_risk'] = self._calculate_overall_risk(
            assessed_changes['risk_assessment']['risk_distribution'],
            assessed_changes['risk_assessment']['total_risk_score']
        )
        
        logger.info(f"Risk assessment complete. Overall risk: {assessed_changes['risk_assessment']['overall_risk']}")
        
        return assessed_changes
    
    def _assess_individual_change(self, change: Dict[str, Any]) -> None:
        """Assess risk level for an individual change"""
        change_type = change.get('type', 'unknown')
        
        # Apply base risk rule
        base_risk = self.RISK_RULES.get(change_type, 'moderate')
        
        # Apply contextual adjustments
        adjusted_risk = self._apply_contextual_adjustments(change, base_risk)
        
        # Update change with risk information
        change['risk_level'] = adjusted_risk
        change['risk_score'] = self.RISK_LEVELS[adjusted_risk]['score']
        change['risk_color'] = self.RISK_LEVELS[adjusted_risk]['color']
        change['risk_description'] = self.RISK_LEVELS[adjusted_risk]['description']
        
        # Add specific risk factors
        change['risk_factors'] = self._identify_risk_factors(change)
        
        # Add mitigation suggestions
        change['mitigation_suggestions'] = self._get_mitigation_suggestions(change)
    
    def _apply_contextual_adjustments(self, change: Dict[str, Any], base_risk: str) -> str:
        """Apply contextual adjustments to base risk level"""
        change_type = change.get('type', '')
        details = change.get('details', {})
        
        # Field-specific adjustments
        if change_type == 'field_added':
            # New required fields are high risk
            if details.get('is_required', False):
                return 'high'
            # New unique fields can cause issues
            elif details.get('is_unique', False):
                return 'moderate'
        
        elif change_type == 'field_requirement_changed':
            # Making field required is higher risk than making it optional
            if details.get('new_required', False) and not details.get('old_required', False):
                return 'high'
            else:
                return 'moderate'
        
        # Layout-specific adjustments
        elif change_type == 'layout_removed':
            # Removing default layout is higher risk
            if 'default' in change.get('description', '').lower():
                return 'high'
        
        return base_risk
    
    def _identify_risk_factors(self, change: Dict[str, Any]) -> List[str]:
        """Identify specific risk factors for a change"""
        risk_factors = []
        change_type = change.get('type', '')
        details = change.get('details', {})
        
        if change_type == 'field_removed':
            risk_factors.extend([
                'Data loss potential',
                'Integration breakage',
                'Report failures',
                'Workflow rule failures'
            ])
        
        elif change_type == 'field_added' and details.get('is_required'):
            risk_factors.extend([
                'Existing record save failures',
                'API integration issues',
                'Data import problems'
            ])
        
        elif change_type == 'layout_removed':
            risk_factors.extend([
                'User interface disruption',
                'Profile assignment issues',
                'User workflow changes'
            ])
        
        elif change_type == 'flexipage_removed':
            risk_factors.extend([
                'Lightning page not found errors',
                'User experience degradation',
                'Component functionality loss'
            ])
        
        return risk_factors
    
    def _get_mitigation_suggestions(self, change: Dict[str, Any]) -> List[str]:
        """Get mitigation suggestions for a change"""
        suggestions = []
        change_type = change.get('type', '')
        
        if change_type == 'field_removed':
            suggestions.extend([
                'Backup data before deployment',
                'Update all reports using this field',
                'Check and update integrations',
                'Review workflow rules and process builder'
            ])
        
        elif change_type == 'field_added':
            suggestions.extend([
                'Test with existing records',
                'Update data import templates',
                'Review API integrations',
                'Test form submissions'
            ])
        
        elif change_type == 'layout_removed':
            suggestions.extend([
                'Verify profile assignments',
                'Test user access to records',
                'Update user training materials'
            ])
        
        elif change_type == 'flexipage_removed':
            suggestions.extend([
                'Test Lightning page navigation',
                'Verify component functionality',
                'Check app builder assignments'
            ])
        
        return suggestions
    
    def _generate_recommendations(self, changes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate overall recommendations based on all changes"""
        recommendations = []
        
        # Count changes by risk level
        risk_counts = {'low': 0, 'moderate': 0, 'high': 0}
        for change in changes:
            risk_counts[change.get('risk_level', 'low')] += 1
        
        # High-level recommendations
        if risk_counts['high'] > 0:
            recommendations.append({
                'priority': 'high',
                'title': 'Critical Testing Required',
                'description': f'{risk_counts["high"]} high-risk changes detected. Comprehensive testing recommended.',
                'actions': [
                    'Perform full regression testing',
                    'Test all integrations',
                    'Validate data integrity',
                    'Review with stakeholders before deployment'
                ]
            })
        
        if risk_counts['moderate'] > 3:
            recommendations.append({
                'priority': 'moderate',
                'title': 'Extended Testing Recommended',
                'description': f'{risk_counts["moderate"]} moderate-risk changes detected.',
                'actions': [
                    'Test affected user workflows',
                    'Validate UI functionality',
                    'Check report accuracy',
                    'Update user documentation'
                ]
            })
        
        if risk_counts['low'] > 5:
            recommendations.append({
                'priority': 'low',
                'title': 'Basic Testing Sufficient',
                'description': f'{risk_counts["low"]} low-risk changes detected.',
                'actions': [
                    'Spot check functionality',
                    'Verify cosmetic changes',
                    'Update help documentation'
                ]
            })
        
        return recommendations
    
    def _generate_test_scenarios(self, changes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate specific test scenarios based on changes"""
        test_scenarios = []
        
        for change in changes:
            change_type = change.get('type', '')
            details = change.get('details', {})
            
            if change_type == 'field_added':
                field_name = details.get('label', 'New Field')
                test_scenarios.append({
                    'title': f'Test New Field: {field_name}',
                    'priority': change.get('risk_level', 'moderate'),
                    'steps': [
                        f'Navigate to record edit page',
                        f'Verify {field_name} is visible and editable',
                        f'Test saving record with and without {field_name} value',
                        f'Verify field appears in related lists and reports'
                    ],
                    'expected_result': f'{field_name} functions correctly without errors'
                })
            
            elif change_type == 'field_removed':
                field_name = details.get('label', 'Removed Field')
                test_scenarios.append({
                    'title': f'Verify Field Removal: {field_name}',
                    'priority': 'high',
                    'steps': [
                        f'Navigate to record pages',
                        f'Verify {field_name} is no longer visible',
                        f'Test saving existing records',
                        f'Check reports for errors'
                    ],
                    'expected_result': f'No references to {field_name} remain, no errors occur'
                })
            
            elif change_type == 'layout_modified':
                layout_name = details.get('name', 'Modified Layout')
                test_scenarios.append({
                    'title': f'Test Layout Changes: {layout_name}',
                    'priority': change.get('risk_level', 'moderate'),
                    'steps': [
                        f'Navigate to records using {layout_name}',
                        f'Verify all fields are properly positioned',
                        f'Test record editing and saving',
                        f'Check related list functionality'
                    ],
                    'expected_result': f'{layout_name} displays correctly with all functionality intact'
                })
        
        return test_scenarios
    
    def _calculate_overall_risk(self, risk_distribution: Dict[str, int], total_risk_score: int) -> str:
        """Calculate overall risk level for all changes"""
        total_changes = sum(risk_distribution.values())
        
        if total_changes == 0:
            return 'low'
        
        # If any high-risk changes exist, overall risk is high
        if risk_distribution['high'] > 0:
            return 'high'
        
        # If more than 50% are moderate risk, overall risk is moderate
        if risk_distribution['moderate'] / total_changes > 0.5:
            return 'moderate'
        
        # Calculate average risk score
        avg_risk_score = total_risk_score / total_changes
        
        if avg_risk_score >= 2.5:
            return 'high'
        elif avg_risk_score >= 1.5:
            return 'moderate'
        else:
            return 'low'
    
    def get_risk_summary(self, assessed_changes: Dict[str, Any]) -> Dict[str, Any]:
        """Get a summary of risk assessment results"""
        risk_assessment = assessed_changes.get('risk_assessment', {})
        
        return {
            'object_name': assessed_changes.get('object_name', 'Unknown'),
            'total_changes': len(assessed_changes.get('changes_detected', [])),
            'overall_risk': risk_assessment.get('overall_risk', 'low'),
            'total_risk_score': risk_assessment.get('total_risk_score', 0),
            'risk_distribution': risk_assessment.get('risk_distribution', {}),
            'high_priority_recommendations': [
                rec for rec in risk_assessment.get('recommendations', [])
                if rec.get('priority') == 'high'
            ],
            'critical_test_scenarios': [
                scenario for scenario in risk_assessment.get('test_scenarios', [])
                if scenario.get('priority') == 'high'
            ]
        }
