const BEM = '^[a-z]+(-[a-z]+)*(__[a-z]+(-[a-z]+)*)?(--[a-z]+(-[a-z]+)*)?$'
const message = 'Use a token from tokens.css'
const TIME = /\d(ms|s)\b/

export default {
  extends: ['stylelint-config-standard', 'stylelint-config-recess-order'],
  rules: {
    'selector-class-pattern': [BEM, { message: 'Use BEM: block__element--modifier' }],
    'selector-max-id': 0,
    'declaration-no-important': true,
    'color-named': ['never', { message }],
    'color-no-hex': [true, { message }],
    'function-disallowed-list': [['/^rgba?$/', '/^hsla?$/', '/^ok/', 'cubic-bezier'], { message }],
    'declaration-property-value-disallowed-list': [
      {
        '/^(transition|animation)/': [TIME, /\bease\b|\bease-/],
        // Rings have no offset or blur and may be written in place.
        'box-shadow': [/^(?!var\(|none|0 0 0 )/],
        '/filter$/': [/blur\(\s*\d/],
      },
      { message },
    ],
  },
  overrides: [
    {
      files: ['src/tokens.css'],
      rules: { 'color-no-hex': null, 'function-disallowed-list': null },
    },
  ],
}
