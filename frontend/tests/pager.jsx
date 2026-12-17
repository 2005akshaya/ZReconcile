import React from 'react'
import { createRoot } from 'react-dom/client'
import { Pager } from '../src/pages/WorkflowPages'

const root = createRoot(document.body.appendChild(document.createElement('section')))
const move = page => root.render(<Pager page={page} more={page === 0} move={move} label="Test" />)
move(0)
