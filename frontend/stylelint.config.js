const BEM = '^[a-z]+(-[a-z]+)*(__[a-z]+(-[a-z]+)*)?(--[a-z]+(-[a-z]+)*)?$'

export default {
  extends: ['stylelint-config-standard', 'stylelint-config-recess-order'],
  rules: {
    'selector-class-pattern': [BEM, { message: 'Use BEM: block__element--modifier' }],
    'selector-max-id': 0,
    'declaration-no-important': true,
  },
}
